"""Check where the eyes actually point after the spine and neck have moved.
Run check_sightline ART > TRACE, then check_sightline.py ART TRACE.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation

art=Path(sys.argv[1]);trace=np.loadtxt(sys.argv[2]);assert trace.shape[1]==67 and np.isfinite(trace).all()

def apply(r,v):return np.einsum('nij,nj->ni',r,np.broadcast_to(v,r.shape[:2]))
def turn(v):return Rotation.from_rotvec(v,degrees=True).as_matrix()
def angle(a,b):
    x=np.linalg.norm(np.cross(a,b),axis=-1);y=np.sum(a*b,axis=-1)
    return np.degrees(np.arctan2(x,y))

scores={}
for role,name in enumerate(('Senn','Neri')):
    mesh=art/('SK_'+name+'.bin')
    rig=np.fromfile(mesh,dtype='S32,<i4,3<f4',count=61,offset=16)
    p=rig['f2'].astype(float);parent=rig['f1']
    assert rig['f0'][59:61].tolist()==[b'eye_r',b'eye_l']
    for hz in (15,30,60,165):
        for count in (1,2):
            a=trace[(trace[:,0]==role)&(trace[:,1]==hz)&(trace[:,2]==count)]
            t,job,age,u,att,occupied=a[:,3:9].T
            assert np.max(t)>10. and np.any(att) and not np.any(att*occupied)
            r={0:Rotation.from_euler('z',a[:,9:10],degrees=True).as_matrix()};loc={0:a[:,10:13]}
            for i,j in enumerate((1,2,3,4,13,18,53,54,59,60)):
                k=parent[j];r[j]=r[k]@turn(a[:,16+3*i:19+3*i]);loc[j]=loc[k]+apply(r[k],p[j]-p[k])
            eyes=np.stack([loc[i] for i in [59,60]],axis=1)
            sight=np.stack([r[i][:,:,0] for i in [59,60]],axis=1)
            def measure(key,mask,point):
                assert mask.sum()>=3,(key,hz,count)
                rays=point[:,None,:]-eyes;err=angle(sight,rays)[mask]
                scores.setdefault(key,[]).append((hz,count,np.median(err),np.percentile(err,95),np.max(err)))
            measure(name+' guest',(t>1.82)&(t<2.10)&(att==1),a[:,13:16])
            if not role:
                tip=a[:,47:50]+apply(turn(a[:,50:53]),[-.3502,0.,-.345])
                assert a[:,46].all() and tip[:,2].min()<1.04
                measure('Senn dip',(t>8.62)&(t<9.43),tip)
                measure('Senn lift',(t>10.23)&(t<10.65),tip)
            else:
                k=46+7*count
                top=a[:,k+1:k+4]+apply(turn(a[:,k+4:k+7]),[0.,0.,.046])
                bind=(job==1)&(u>.53)&(u<.91);assert a[bind,k].all()
                measure('Neri clasp',bind,top)
                measure('Neri release',(job==4)&(u>.38)&(u<.61),top)
                target=np.broadcast_to([106.515,5.98,1.394],top.shape)
                measure('Neri approach',(job==3)&(age>14.07),target)
            dt=np.diff(t);same=dt<1.01/hz
            for j,limit in ((13,99.),(18,135.),(59,370.),(60,370.)):
                # Local joints: no snapping, even while the body turns under them.
                rel=r[parent[j]].transpose(0,2,1)@r[j];motion=Rotation.from_matrix(rel[1:]@rel[:-1].transpose(0,2,1)).magnitude()
                assert np.max(np.degrees(motion[same])/dt[same])<limit,(name,j,hz)
for title,runs in scores.items():
    print(title,'worst median, p95 and peak degrees',np.round(np.max(np.array(runs)[:,2:],axis=0),3),flush=True)
assert len(scores)==7 and all(len(runs)==8 for runs in scores.values())
for title,runs in scores.items():
    for hz,count,med,q95,peak in runs:
        assert med<3. and q95<5. and peak<7.,('lost sight of the work',title,hz,count,med,q95,peak)
print('Each worker fixes both eyes on the real moving tool and the visitor without altering the arms.')
