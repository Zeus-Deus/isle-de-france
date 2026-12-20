"""Independent UV, anatomical-pair and oriented welded-edge checks."""
from pathlib import Path
import sys
import numpy as np


def check(file):
    with np.load(file,allow_pickle=False) as d:
        t=d['tri'];p=d['p'].astype(float);uv=d['uv'].astype(float)[t];j=d['joint'];w=d['weight']
        n=d['bones'].tolist();J=d['pivot'].astype(float);s=d['surface']
    _,inv=np.unique(p,axis=0,return_inverse=True)
    q=inv.ravel()[t]
    e=q[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,i,count=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True)
    winding=np.bincount(i.ravel(),weights=np.sign(e[:,1]-e[:,0]))
    assert count.max()==2 and np.all(winding[count==2]==0)
    assert len(np.unique(np.sort(q,axis=1),axis=0))==len(q)
    a,b,c=p[t].transpose(1,0,2)
    cross=np.cross(b-a,c-a);N=cross/np.linalg.norm(cross,axis=1,keepdims=True)
    up=s[t[:,0]]==5
    for sign,side in [(1,'r'),(-1,'l')]:
        right=up&(a[:,1]*sign>0);eye=J[n.index('eye_'+side)]
        assert ((a[right]-eye)*N[right]).sum(1).min()>.01
        assert np.all(j[t[right],0]==n.index('eye_'+side))
        assert np.all(w[t[right],0]==255)
        for k in ['lid_upper','lid_lower','brow']:
            assert (w[j==n.index(k+'_'+side)]>0).any()
    for k in ['upperarm','lowerarm','hand','thigh','calf','foot']:
        assert np.max(abs(J[n.index(k+'_l')]-J[n.index(k+'_r')]*[1,-1,1]))<1.e-4
    assert (p[(s==0)&(np.abs(p[:,1])<.17),2]>J[n.index('eye_l'),2]-.20).all()
    floor=(p[:,2]<.00001)
    assert set(np.sign(p[floor,1]))=={-1,1} and np.all(s[floor]>=3)
    extent=np.ptp(uv,axis=1).max();area=abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
    print(Path(file).stem,len(q),'triangles',sum(count==1),'trim edges; maximal UV span',extent,'singular UV triangles',sum(area<1.e-15))
    assert extent<.13 and (area>1.e-15).all()


if __name__=='__main__':
    for file in sys.argv[1:] or ['art/Senn.npz','art/Neri.npz']:check(file)
