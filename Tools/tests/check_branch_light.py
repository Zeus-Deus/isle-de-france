"""Compare grain inside the projected old branch on the real crouch route.
Frozen control: require identical branch, camera, inputs, light, clock and
lens; don't classify the rendered wood using its changing brightness.
"""
from pathlib import Path
import sys,csv,json,cv2,numpy as np
from scipy.spatial.transform import Rotation
cv2.setNumThreads(1)

def sample(base,first,second):
    controls=[]
    for t in (first,second):
        data=json.loads((t/'take.json').read_text());assert data['route']=='inspect' and data['packaged'] and data['working_hdr']
        poses=list(csv.DictReader((t/'route.csv').open()));assert len(poses)==data['frames']==232
        controls.append(([data[k]for k in 'w h rate warm study screen live_sky postprocess_gi final_gather'.split()],[[r[k]for k in 'key world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]for r in poses]))
    assert controls[0]==controls[1]
    h,w=data['h'],data['w'];assert w>=1600
    model=next(s for s in json.loads((base/'placement.json').read_text())['stands']if s['mesh']=='SM_WrackWood3')
    x,y,z,yaw,pitch,roll,sx,sy,sz=model['poses'][0];assert abs(x+56.)<.01 and abs(y-455.)<.01
    f=base/(model['mesh']+'.bin');_,n,k,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
    tri=np.memmap(f,'<u4',mode='r',offset=16+72*n,shape=(k,3));part=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(v[:,:3]*[sx,sy,sz])+np.array([x,y,z])*.01
    all_stats=[]
    for j in (114,124,145):
        r=poses[j];eye=np.array([float(r[key])for key in 'eyex eyey eyez'.split()])*.01
        a,b,c=np.deg2rad([float(r[key])for key in 'yaw pitch roll'.split()]);assert b<-.98 and r['key']=='C'
        d=np.array([np.cos(a),np.sin(a),0.]);Z=np.array([0.,0.,1.]);forward=d*np.cos(b)+Z*np.sin(b);right=np.array([-d[1],d[0],0.])*np.cos(c)-(Z*np.cos(b)-d*np.sin(b))*np.sin(c);up=np.cross(forward,right)
        q=part-eye;scale=.5*w/np.tan(np.deg2rad(44))/(q@forward);pts=np.rint(np.c_[.5*w+scale*(q@right),.5*h-scale*(q@up)]).astype('i')
        mask=np.zeros((h,w),'u1');assert pts[:,0].min()>0 and pts[:,0].max()<w and pts[:,1].min()>0 and pts[:,1].max()<h
        for idx in tri:cv2.fillConvexPoly(mask,pts[idx],1)
        core=cv2.erode(mask,np.ones((7,7),'u1'))>0;assert core.sum()>.00085*w*h
        sky=np.s_[int(.14*h):int(.38*h),int(.11*w):int(.31*w)]
        obs=[]
        for path in (first,second):
            img=cv2.imread(str(path/f'view_{j:05d}.png')).astype('f')@np.float32([.072,.715,.213]);contrast=img-cv2.GaussianBlur(img,(0,0),2.6)
            obs.append([np.std(contrast[core]),np.percentile(abs(contrast[core]),85),np.median(img[core]),np.mean(img[core]<27),np.std(contrast[sky]),np.median(img[sky])])
        all_stats.append(obs)
    a,b=np.median(all_stats,axis=0);print('Interior, p85, median, dark, nearby SD & median',core.sum(),np.round([a,b],3))
    assert b[0]>1.031*a[0] and b[1]>1.05*a[1],'no extra grain survives in the crouched view'
    assert .8<b[2]/a[2]<1.04 and b[3]<a[3]+.049,'brown wash or black grooves'
    assert .89<b[4]/a[4]<1.11 and abs(b[5]-a[5])<6.,'ambient or metering change'
if __name__=='__main__':sample(*map(Path,sys.argv[1:]))
