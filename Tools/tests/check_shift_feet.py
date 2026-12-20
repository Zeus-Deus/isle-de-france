"""Measure sole support on the actual chipped paving during a FIT1 visit.
Run with ART TRACE SUPPORT. Produce SUPPORT using check_shift_plant on this
exact TRACE. A level toe passing just over the paving need not be planted.
"""
from pathlib import Path
import sys
import numpy as np
from numba import njit
from scipy.sparse import csr_matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_shift_trace import read,mesh,worker,matrix


@njit
def bearing(points,tiles,cells):
    n=len(points);gap=np.full(n,np.inf)
    for i in range(n):
        for p in points[i]:
            x,y,z=p
            if z>.33+gap[i]:continue
            j=int((x-105.)*10);k=int((y+6.)*10)
            if not (0<=j<36 and 0<=k<130):continue
            for slot in cells[j,k]:
                if slot<0:break
                a,u,v=tiles[slot]
                s=x-a[0];t=y-a[1]
                det=u[0]*v[1]-u[1]*v[0]
                l=(s*v[1]-t*v[0])/det;m=(t*u[0]-s*u[1])/det
                if l>=-1.e-8 and m>=-1.e-8 and l+m<=1.+1.e-8:
                    gap[i]=min(gap[i],z-(a[2]+l*u[2]+m*v[2]))
    return gap


def paving(art):
    v,f=mesh(art/'SM_MeasureStreet.bin');tri=v[f,:3].astype(float)
    lo=tri.min(1);hi=tri.max(1)
    work=((lo<[108.6,7.,.33])&(hi>[105.,-6.,.298])).all(1)&(hi[:,2]<.33)
    a,b,c=tri[work].transpose(1,0,2);u=b-a;v=c-a
    tiles=np.stack([a,u,v],axis=1)[np.cross(u,v)[:,2]>1.e-12]
    assert len(tiles)>64
    ends=tiles.copy();ends[:,1:]+=tiles[:,:1]
    bins={}
    for i,t in enumerate(ends):
        grid=np.floor((t[:,:2]-[105.,-6.])*10).astype(int);x,y=grid.min(0);X,Y=grid.max(0)
        for j in range(max(x,0),min(X+1,36)):
            for k in range(max(y,0),min(Y+1,130)):bins.setdefault((j,k),[]).append(i)
    cells=np.full((36,130,max(map(len,bins.values()))),-1,dtype=np.int32)
    for key,ids in bins.items():cells[key][:len(ids)]=ids
    return tiles,cells


def test(art,trace,support):
    info,poses=read(trace);tiles,cells=paving(art)
    samples=np.loadtxt(support)
    assert samples.shape==(len(info),5) and np.array_equal(samples[:,0],np.arange(len(info)))
    assert np.array_equal(samples[:,[1,2,4]],info[:,[2,3,0]])
    assert set(samples[:,3])=={1.,2.,3.}
    planted=samples[:,3].astype(int)
    for role,who in enumerate(('Senn','Neri')):
        piv,_,p,j,w,_=worker(art/('SK_'+who+'.bin'))
        bones=poses[:,role,:61];r=matrix(bones[:,:,3:]);x=bones[:,:,:3]-np.einsum('tijk,ik->tij',r,piv)
        frame=np.concatenate([r,x[:,:,:,None]],axis=-1).transpose(1,3,0,2).reshape(61*4,-1)
        gaps=[]
        for side in range(2):
            ids=np.flatnonzero((p[:,2]<.03)&((p[:,1]>0)==side));assert len(ids)>500
            bind=p[ids];cols=(j[ids,None,:].astype(np.int32)*4+np.arange(4)[None,:,None]).transpose(0,2,1)
            vals=w[ids,:,None]*np.c_[bind,np.ones(len(bind))][:,None,:]
            skin=csr_matrix((vals.ravel(),cols.ravel(),np.arange(len(ids)+1)*16),shape=(len(ids),61*4));skin.eliminate_zeros()
            pieces=[]
            for i in range(0,len(bones),96):
                pts=(skin@frame[:,3*i:3*(i+96)]).reshape(len(ids),-1,3).transpose(1,0,2)
                pieces.append(bearing(pts,tiles,cells))
            gaps.append(np.concatenate(pieces))
        gaps=np.array(gaps)*1000
        assert np.isfinite(gaps).all()
        best=gaps.min(0)
        print(who,'closest sole to paving (mm), min/median/p95/max',np.percentile(best,[0,50,95,100]).round(4),flush=True)
        assert best.min()>-2. and best.max()<6.,'unsupported weight or embedded sole'
        still=np.ones(len(best),bool) if not role else np.isin(info[:,2],[0,1,2,4,5])
        assert np.abs(gaps[:,still]).max()<6.
        if not role:continue
        for state,label in ((3,'out'),(6,'back')):
            walk=info[:,2]==state
            assert walk.sum()>100 and np.ptp(bones[walk,0,1])>8.9
            for side in range(2):
                up=(gaps[side]>11.)&walk;down=(gaps[side]<4.)&walk
                assert up.sum()>30 and down.sum()>80 and not np.any(up&(gaps[1-side]>4.))
                # Check bearing throughout support, including heel strike
                # and toe-off. Only measure ankle slip in the flat portion.
                loaded=walk&((planted&(1<<side))!=0)
                assert np.abs(gaps[side,loaded]).max()<6. and not np.any(loaded&up)
                foot=bones[:,11+side,:3];dz=np.abs(r[:,11+side,2,0]);flat=loaded&(dz<1.e-6)
                pairs=flat[:-1]&flat[1:]&(np.diff(info[:,0])<.055)
                drift=np.linalg.norm(np.diff(foot,axis=0)[pairs],axis=1)*1000
                print(label,side,len(drift),'flat samples, max slip (mm)',drift.max().round(5),flush=True)
                assert len(drift)>25 and drift.max()<.3
    print('Every observed weight transfer supported; not rendered cloth or shadows.')


if __name__=='__main__':test(*(Path(p) for p in sys.argv[1:]))
