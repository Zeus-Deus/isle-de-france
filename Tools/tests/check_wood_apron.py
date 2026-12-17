"""Contact should collect a few millimetres of shell and darker grains where
an actual branch enters the bed, never a stain around its mesh origin. Test
against independently transformed lower vertices in the gamespace static mesh.
No change to the water's hydraulic survey or the boulder trials is permitted.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground

d=Path(sys.argv[-1]);p=json.loads((d/'placement.json').read_text());g=Ground(d)
img=cv2.imread(str(d/'T_StoneBed.png'),-1)
assert img.shape==(2048,4096,4)
rows=[]; centres=[]
for m in p['stands']:
    if not m['mesh'].startswith('SM_WrackWood'):continue
    f=d/(m['mesh']+'.bin');_,n,_,_=np.fromfile(f,'<u4',4)
    xyz=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))[:,:3]
    for x,y,z,yaw,pitch,roll,sx,sy,sz in m['poses']:
        if abs(x)>1440 or y<167 or y>850:continue
        pts=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(xyz*[sx,sy,sz])+np.array([x,y,z])*.01
        under=pts[:,2]-g.height(pts[:,0],pts[:,1]);low=pts[under<.006,:2]
        if len(low)<22:continue
        origin=np.round((pts[:,:2].mean(0)+[16.,6.])*128.).astype(int)-65
        a,b=((low+[16.,6.])*128.).astype(int).T-origin[:,None]
        mask=np.zeros((130,130),'u1');mask[b,a]=1
        dist=cv2.distanceTransform(1-mask,cv2.DIST_L2,5)
        near=(dist<=2.5)&(dist>0);outside=(dist>=10.)&(dist<15.)
        u,v=origin;patch=img[v:v+130,u:u+130].astype('f')/255.
        alpha=patch[:,:,3];grad=np.linalg.norm(2.*patch[:,:,1:3]-1.,axis=-1)
        rows.append([np.mean(alpha[near]>.14),np.mean(alpha[outside]>.14),np.percentile(grad[near],77),np.mean(patch[:,:,0][near]<.29)])
        centres.append(np.array([x,y])*.01)
rows=np.array(rows);print('Registered wood objects',len(rows),'proximal, outside, slope, darker shells',np.round(np.median(rows,axis=0),4))
assert len(rows)>=6 and np.quantile(rows[:,0],.25)>.48,'no pressure at the actual low points'
assert np.median(rows[:,1])<.045 and np.median(rows[:,2])>.052 and .09<np.median(rows[:,3])<.95,'ring, missing slope or uniform paint'
if len(sys.argv)==3:
    before=Path(sys.argv[1]);old=cv2.imread(str(before/'T_StoneBed.png'),-1)
    for name in ['T_WetRim.png','T_Channels.png','T_FootingWater.png']:
        assert (d/name).read_bytes()==(before/name).read_bytes()
    changed=np.any(old!=img,axis=2)
    print('Changed pixels',changed.sum(),'in hard shoulder',np.count_nonzero(changed&(old[:,:,3]>34)))
    assert 400<changed.sum()<88000 and not np.any(changed&(old[:,:,3]>34))
    assert not changed[:768,:].any()
