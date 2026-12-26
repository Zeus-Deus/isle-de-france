"""CPU pose & material approximation from real transfer and check_picpic.cc trace.
Not an engine render. One thread. Supply transfer, trace, output folder.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image
from numba import njit

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_picpic_assets import field,load
from picpic import forks,smooth,norm,twist


def deform(v,pose):
    spread,stroke,flex,look,dip,lean,tail,tuck,feed=pose[11:]
    p=v[:,:3].astype(float)*100
    tag=v[:,13];part=np.abs(tag);side=np.sign(tag);weight=v[:,12].astype(float)
    head=weight*(part<=3);fan=weight*(part==6)
    tip=side*spread*flex*smooth(3,7,abs(v[:,11]))
    bow=-lean*np.where(part==5,0,np.where(part==4,weight,1))
    mask=part==7
    p[mask]=(1.-spread)*p[mask]+spread*v[mask,10:13]
    p[:,0]-=.81*tuck*np.where(part==4,1.-weight,part==5)
    p[:,2]+=.87*tuck*np.where(part==4,1.-weight,part==5)

    def turn(i,j,a,x,y):
        c=np.cos(a);s=np.sin(a);u=p[:,i]-x;w=p[:,j]-y
        p[:,i]=x+c*u-s*w;p[:,j]=y+s*u+c*w
    turn(1,2,tip*mask,side*3.2,2.77)
    turn(1,2,mask*side*spread*stroke,side*.84,2.84)
    pivot=np.where(part==6,-2.,1.)
    turn(0,2,-dip*head-tail*fan,pivot,np.where(part==6,2.02,2.85))
    turn(0,1,look*head-side*.128*fan*tuck,pivot,0)
    turn(0,2,bow,0,1.22)
    return p


def local(q,trees,trace):
    frames=[]
    for i,index in enumerate([35,74]):
        row=trees[index];m=trace[trace[:,0]==i].copy()
        _,idx=cKDTree(q[:,:2]).query(row[:2]);t=q[idx]-row[:3]
        yaw=np.arctan2(t[1],t[0]);rot=Rotation.from_euler('z',yaw)
        m[:,5:8]=rot.inv().apply(m[:,5:8]-row[:3]);m[:,8]-=np.degrees(yaw)
        frames.append(m)
    return np.vstack(frames)


def transform(p,row):
    return Rotation.from_euler('ZYX',row[8:11]*[1,-1,-1],degrees=True).apply(p)+row[5:8]


def validate(v,spray,trace):
    tag=np.abs(v[:,13]);claw=tag==5
    foot=v[claw,:3]*100
    for side in (-1,1):
        points=foot[foot[:,1]*side>0]
        radius=np.hypot(points[:,0],points[:,2]);contact=abs(radius-.22)
        assert contact.min()<.005 and radius.min()>.175 and (contact<.013).sum()>10
        assert np.any(points[:,2]<-.19)
    twigs=forks()
    node=trace[:,3].astype(int)
    pins=twigs[node//2].copy();pins+=Rotation.from_euler('z',twist()[node//2,None],degrees=True).apply(np.array([[0,8,0]]))*np.where(node%2,1.,-1.)[:,None]
    perched=~np.isin(trace[:,4],[2,3])
    pin_error=np.linalg.norm(trace[perched,5:8]-pins[perched],axis=1).max()
    assert pin_error<.001 and np.all(trace[perched,18]==0)
    full=trace[trace[:,19]>.99999][0]
    bill=deform(v,full)[v[:,0].argmax()]
    gap=np.linalg.norm(bill-[3.31,0,-.24])-.25
    print('grip error cm',pin_error,'toe radius cm',radius.min(),'glean gap cm',gap)
    assert abs(gap)<.04
    actual=transform(deform(v,full),full)[np.abs(v[:,13])==2]
    tip_error=cKDTree(spray[spray[:,13]==13,:3]*100).query(actual)[0].min()
    print('bill to nearest bud vertex cm',tip_error)
    assert tip_error<.04
    # Bound every vertex using the sum of the two rigid lever radii.
    # Linear shoulder blend between folded and open lies inside the same ball.
    for side in (-1,1):
        shell=v[v[:,13]==side*7]
        for p in (shell[:,:3]*100,shell[:,10:13]):
            hand=np.linalg.norm(p-[0,side*3.2,2.77],axis=1)
            # Wrist to shoulder, shoulder to lean pivot, then pivot to origin.
            assert (hand+2.402+1.83+1.22).max()<12.
    wing=tag==7
    pts=v[~wing,:3]*100
    axes=np.where((tag[~wing]==6)[:,None],[-2,0,2.02],[1,0,2.85])
    assert (np.linalg.norm(pts-axes,axis=1)+np.linalg.norm(axes-[0,0,1.22],axis=1)+1.22+1.20).max()<12.
    chosen=np.vstack((trace[trace[:,4]==3][::11],trace[trace[:,4]==2][::17],trace[perched][::700]))
    low=np.full(3,np.inf);high=-low
    for row in chosen:
        p=deform(v,row);low=np.minimum(low,p.min(0));high=np.maximum(high,p.max(0))
        assert np.allclose(p[v[:,13]==7],p[v[:,13]==-7]*[1,-1,1],atol=1.e-5)
    print(len(chosen),'posed meshes local cm bounds',low.round(3),high.round(3))
    assert np.max(np.abs([high,low]))<12 and high[1]>7. and low[1]<-7.
    # Find crown intrusions and check against the actual non-perch foliage.
    flight=trace[trace[:,4]==3]
    support=spray[spray[:,13]!=11,:3]*100
    near=cKDTree(support).query(flight[:,5:8])[0]
    print('flight near bark/leaf/bud',round(near.min(),4))




@njit
def hit_edge(a,b,c,d,e):
    # Moller-Trumbore, bounded to an edge. Ignore contacts within numeric epsilon.
    x,y,z=b[0]-a[0],b[1]-a[1],b[2]-a[2]
    u,v,w=d[0]-c[0],d[1]-c[1],d[2]-c[2]
    h,j,k=e[0]-c[0],e[1]-c[1],e[2]-c[2]
    px,py,pz=y*k-z*j,z*h-x*k,x*j-y*h
    det=u*px+v*py+w*pz
    if abs(det)<1.e-11:return False
    rx,ry,rz=a[0]-c[0],a[1]-c[1],a[2]-c[2]
    s=(rx*px+ry*py+rz*pz)/det
    if s<0 or s>1:return False
    qx,qy,qz=ry*w-rz*v,rz*u-rx*w,rx*v-ry*u
    t=(x*qx+y*qy+z*qz)/det
    if t<0 or s+t>1:return False
    depth=(h*qx+j*qy+k*qz)/det
    return 0.<depth<1.


@njit
def overlap(points,faces,tags,branch,lo,hi,kind,indices):
    for i in range(len(faces)):
        a,b,c=faces[i]
        for k in indices:
            if tags[a]==5 and kind[k]==11:continue  # pad on grip
            valid=True
            for axis in range(3):
                x,y,z=points[a,axis],points[b,axis],points[c,axis]
                if min(x,y,z)>hi[k,axis] or max(x,y,z)<lo[k,axis]:
                    valid=False;break
            if not valid:continue
            for j in range(3):
                p,r,s=points[faces[i,j]],points[faces[i,(j+1)%3]],points[faces[i,(j+2)%3]]
                u,v,w=branch[k,j],branch[k,(j+1)%3],branch[k,(j+2)%3]
                if hit_edge(p,r,u,v,w) or hit_edge(u,v,p,r,s):return tags[a],kind[k],k
    return 0,0,-1


def clearance(v,f,spray,g,trace):
    # Independent trace samples, including rotated perches. Test wing and body
    # triangles, not just the root capsule; exclude intentional claw contact.
    branch=spray[g,:3].astype(float)*100
    lo=branch.min(1);hi=branch.max(1);kind=spray[g[:,0],13].astype(int)
    center=(lo+hi)*.5
    radius=np.linalg.norm(hi-center,axis=1)
    tree=cKDTree(center);tags=np.abs(v[:,13]).astype(int)
    sample=np.vstack([trace[trace[:,4]==3],trace[trace[:,4]==2][::2],trace[trace[:,19]>.98][::13],trace[::250]])
    count=0;bad=[];cache={}
    for row in sample:
        p=row[5:8];ids=np.array(tree.query_ball_point(p,radius.max()+9.8),dtype=np.int64)
        near=ids[np.linalg.norm(center[ids]-p,axis=1)<radius[ids]+9.8]
        if not len(near):continue
        points=transform(deform(v,row),row)
        ids=near[np.all((points.min(0)<=hi[near])&(points.max(0)>=lo[near]),axis=1)]
        if not len(ids):continue
        count+=1
        a,b,k=overlap(points,f,tags,branch,lo,hi,kind,ids)
        if k>=0:
            key=int(row[3]),int(row[4]),int(a),int(b)
            if key not in cache:cache[key]=(round(float(row[1]),3),center[k].round(2).tolist())
            bad.append(key)
    print('sampled',len(sample),'near branch',count,'non-grip triangle hits',len(bad),list(cache.items())[:12])
    assert not bad


def crown(q,trees,trace):
    import wood
    model=wood.Grove(3);model.structure();model.sprays();model.dieback()
    surfaces=[];mounts=[]
    for surface in (model.wood,model.leaf):
        p,f=[np.vstack(col) for col in list(zip(*surface.parts))[:2]]
        surfaces.append(p[f])
    for site,index in enumerate([35,74]):
        row=trees[index]
        _,idx=cKDTree(q[:,:2]).query(row[:2]);t=q[idx]-row[:3]
        rot=Rotation.from_euler('ZYX',[np.deg2rad(row[3])-np.arctan2(t[1],t[0]),*np.deg2rad(-row[4:6])])
        matrix=rot.as_matrix().T*row[6]*100
        branch=np.vstack(surfaces)@matrix
        bark,faces=[np.vstack(col) for col in list(zip(*model.wood.parts))[:2]]
        # Preview only: fit the actual stem surface with the new bark colour.
        points=bark@matrix
        v=np.zeros((len(points),18));v[:,10:12]=points[:,[0,2]]*.07
        v[:,13:]=[10,.085,.056,.034,.75]
        eye=Rotation.from_euler('z',-np.arctan2(t[1],t[0])).apply(q[idx-6]-row[:3])+[0,0,162]
        mounts.append((points,v,faces,eye))
        # Ray parity on the actual merged crown and root surfaces. The socket
        # must be inside wood, not just close to the estimated axis.
        start=np.array([53.,-24.,105.]);end=start+[726.,3.4,1.8]
        count=sum(hit_edge(start,end,*triangle) for triangle in branch[:len(surfaces[0])])
        assert count%2==1
        # Min distance to triangle AABBs is a lower bound on true clearance.
        lo=branch.min(1);hi=branch.max(1)
        moving=np.unique(trace[trace[:,0]==site,5:8],axis=0)
        pick=np.all((lo<moving.max(0)+50)&(hi>moving.min(0)-50),axis=1)
        near=50.
        for a,b in zip(lo[pick],hi[pick]):
            gap=np.linalg.norm(np.maximum(0,np.maximum(a-moving,moving-b)),axis=1).min()
            near=min(near,gap)
        print('socket',index,'inside wood, crown AABB clearance cm',round(float(near),3))
        assert near>12.
    return mounts


@njit
def raster(p,f,n,attr,tex,canvas,depth):
    height,width=depth.shape
    for k in range(len(f)):
        i,j,h=f[k]
        a,b,c=p[i],p[j],p[h]
        dx,dy=b[0]-a[0],b[1]-a[1];ex,ey=c[0]-a[0],c[1]-a[1]
        det=dx*ey-dy*ex
        if abs(det)<.00001:continue
        part=abs(attr[i,3]);flip=1. if det<0 else -1.
        for y in range(max(0,int(min(a[1],b[1],c[1]))),min(height,int(max(a[1],b[1],c[1]))+1)):
            for x in range(max(0,int(min(a[0],b[0],c[0]))),min(width,int(max(a[0],b[0],c[0]))+1)):
                u=((x-a[0])*ey-(y-a[1])*ex)/det
                w=((y-a[1])*dx-(x-a[0])*dy)/det
                if min(u,w,1-u-w)<0:continue
                t=1-u-w;z=t*a[2]+u*b[2]+w*c[2]
                if depth[y,x]>=z:continue
                depth[y,x]=z
                r=t*attr[i,4]+u*attr[j,4]+w*attr[h,4]
                g=t*attr[i,5]+u*attr[j,5]+w*attr[h,5]
                blue=t*attr[i,6]+u*attr[j,6]+w*attr[h,6]
                rough=t*attr[i,7]+u*attr[j,7]+w*attr[h,7]
                s=t*attr[i,0]+u*attr[j,0]+w*attr[h,0];l=t*attr[i,1]+u*attr[j,1]+w*attr[h,1]
                if part==7:
                    s,l=r,2*g-1;v=blue*blue*1.27;r,g,blue=.246*v,.208*v,.168*v
                grain=tex[int(512*l)%512,int(512*s)%512]
                shade=1.;nx=0.;ny=0.
                if part==1:
                    shade+=.49*(grain[0]-.5);nx=.38*(grain[1]-.5);ny=.38*(grain[2]-.5)
                if part==6 or part==7:
                    wear=max(0.,abs(l)-.49)*1.95+.45*max(0.,s-.86)*7.1
                    shade+=.64*wear+.23*max(0.,1.-abs(l)*13.)+.18*(grain[1]-.5)+.029*np.sin((s*47-abs(l)*3.2)*6.28318)
                if part==12:shade=.75+.57*grain[0]
                elif part>=10:shade=.59+.85*grain[2]
                X=flip*(n[i,0]*t+n[j,0]*u+n[h,0]*w)+nx
                Y=flip*(n[i,1]*t+n[j,1]*u+n[h,1]*w)+ny
                Z=flip*(n[i,2]*t+n[j,2]*u+n[h,2]*w)
                d=max(.00001,np.sqrt(X*X+Y*Y+Z*Z));X/=d;Y/=d;Z/=d
                lambert=max(0.,X*.42+Y*.77+Z*.48)
                light=.51+.22*Y+.83*lambert
                half=max(0.,.246*X+.444*Y+.86*Z)
                spec=(.012+.04*(1.-rough))*half**(3./(rough*rough))
                if rough<.19:spec+=.73*half**240+.066*max(0.,Y-.27)
                for ch,albedo in enumerate((r,g,blue)):
                    canvas[y,x,ch]=(albedo*shade*light+spec)**.454545


def image(objects,center,az,el,width,height,span,distance=None):
    angle=np.deg2rad(az);tilt=np.deg2rad(el)
    eye=np.array([np.cos(angle)*np.cos(tilt),np.sin(angle)*np.cos(tilt),np.sin(tilt)])
    right=norm(np.cross([0,0,1.],eye));up=np.cross(eye,right)
    basis=np.stack([right,up,eye],axis=1)
    canvas=np.zeros((2*height,2*width,3));depth=np.full(canvas.shape[:2],-np.inf)
    canvas[:]=np.linspace([.64,.701,.647],[.274,.342,.26],height*2)[:,None]
    for p,v,f,tex in objects:
        a,b,c=p[f].transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        n=norm(np.stack([np.bincount(f.ravel(),np.repeat(ch,3),minlength=len(v)) for ch in normal.T],axis=1))
        view=(p-center)@basis
        if distance is not None:
            den=distance-view[:,2]
            f=f[np.all(den[f]>1.,axis=1)]
            view[:,:2]*=(distance/np.maximum(den,1.))[:,None]
        pos=view*[2*width/span,-2*width/span,1]+[width,height,0]
        raster(pos,f,n@basis,v[:,10:],tex,canvas,depth)
    return Image.fromarray(np.uint8(np.clip(canvas*255,0,255))).resize((width,height),Image.Resampling.LANCZOS)


def pictures(out,folder,v,f,spray,g,trace,mounts):
    nap,blade=[np.array(Image.open(out/('T_PicPic'+k+'.png')))/255. for k in ['Nap','Blade']]
    perch=trace[(trace[:,0]==0)&(trace[:,2]==0)&(trace[:,4]==0)]
    feed=trace[trace[:,19]>.99999][0]
    air=trace[(trace[:,11]>.99)&(trace[:,12]>.78)][0]
    calm=perch[np.argmin(abs(perch[:,14]))]
    def obj(row):return deform(v,row),v,f,nap
    pic=Image.new('RGB',(1400,1040))
    for i,(pose,az,el) in enumerate([(calm,-90,4),(perch[0],-19,10),(feed,92,4),(air,123,53)]):
        objects=[obj(pose)]
        if i!=3:objects.append((Rotation.from_euler('z',-pose[8],degrees=True).apply(spray[:,:3]*100-pose[5:8]),spray,g,blade))
        result=image(objects,[-.86,0,2.12 if i!=3 else 3.2],az,el,700,520,11.8 if i!=3 else 17.8)
        pic.paste(result,((i%2)*700,(i//2)*520))
    pic.save(folder/'profile.png')
    a=trace[(trace[:,0]==0)&(trace[:,1]==0)]
    objects=[(spray[:,:3]*100,spray,g,blade)]+[(transform(deform(v,row),row),v,f,nap) for row in a]
    image(objects,[123,0,160],32,8,1460,860,320).save(folder/'canopy.png')
    for site,(p,wood,faces,eye) in enumerate(mounts):
        # ~78 degree horizontal FoV from the tread. Fixed look, same eye before
        # and after the approach in the trace. No other scene layers or shadows.
        target=np.array([158.,0.,164.]);offset=eye-target;distance=np.linalg.norm(offset)
        yaw=np.degrees(np.arctan2(offset[1],offset[0]));tilt=np.degrees(np.arcsin(offset[2]/distance))
        pair=Image.new('RGB',(1400,1400))
        for frame,time in enumerate([29.,31.5]):
            birds=trace[(trace[:,0]==site)&(trace[:,1]==time)]
            objects=[(p,wood,faces,blade),(spray[:,:3]*100,spray,g,blade)]
            for row in birds:objects.append((transform(deform(v,row),row),v,f,nap))
            pair.paste(image(objects,target,yaw,tilt,1400,700,distance*1.62,distance),(0,frame*700))
        pair.save(folder/f'tread{site}.png')
    airborne=trace[(trace[:,0]==0)&(trace[:,2]==0)&(trace[:,4]==3)]
    series=airborne[airborne[:,1]<airborne[0,1]+.3]
    sheet=Image.new('RGB',(1260,660))
    for i,row in enumerate(series[::3][:6]):
        im=image([obj(row)],[-.3,0,2.7],-59,20,420,330,18)
        sheet.paste(im,((i%3)*420,(i//3)*330))
    sheet.save(folder/'stroke.png')


if __name__=='__main__':
    out,log,folder=map(Path,sys.argv[1:]);folder.mkdir(exist_ok=True,parents=True)
    v,f=load(out/'SM_PicPic.bin');spray,g=load(out/'SM_PicPicSpray.bin')
    q,trees,roots=field();trace=local(q,trees,np.loadtxt(log))
    validate(v,spray,trace)
    mounts=crown(q,trees,trace)
    clearance(v,f,spray,g,trace)
    pictures(out,folder,v,f,spray,g,trace,mounts)
