"""A low-angle key should not alternate between sharp pinpoints of light
and fully dark facets at a distance. Measure incident cosines, not the picture.
A reference run additionally proves the silhouette, folds, indices, chart
registration and all unrelated colours stayed intact on both halves.
"""
from pathlib import Path
import sys,numpy as np

def study(root):
    info=[];sets=[]
    for half in ('North','South'):
        f=root/('SM_Brabant'+half+'.bin');_,nv,nf,_=map(int,np.fromfile(f,'<u4',4))
        v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18));t=np.memmap(f,'<u4',mode='r',offset=16+72*nv,shape=(nf,3))
        p=v[:,:3];n=v[:,3:6];x,y,z=p.T
        assert np.isfinite(n).all() and abs(np.linalg.norm(n,axis=1)-1.).max()<.0002
        assert np.abs(np.sum(n*v[:,6:9],axis=1)).max()<.0004
        area=(z>204)&(y<1000)&(z<501)&(x>-235)&(x<490)
        tri=t[area[t].all(1)];a,b,c=p[tri].transpose(1,0,2);g=np.cross(b-a,c-a);g/=np.linalg.norm(g,axis=1,keepdims=True)
        assert (g*n[tri].mean(1)).sum(1).min()>.166,'inward facing normal'
        e=np.linalg.norm(b-a,axis=1);short=(e<3.6)&(e>.7)
        assert short.sum()>65000
        sun=np.array([-.068,-.978,.198],'f');inc=np.maximum(0.,n@sun)
        edge=abs(inc[tri[short,0]]-inc[tri[short,1]])
        info.append([np.percentile(edge,95),np.mean(edge>.35),inc[area].mean(),inc[area].std(),np.mean(inc[area]<.05)])
        sets.append((v,t))
    info=np.array(info);print(root.name,'p95 west-light step, sharp fraction, mean, SD and unlit fraction',info.round(5),flush=True)
    return info,sets

before,after=map(Path,sys.argv[1:]);a,u=study(before);b,v=study(after)
for (r,s),(p,t) in zip(u,v,strict=True):
    assert np.array_equal(s,t) and np.array_equal(r[:,:3],p[:,:3]) and np.array_equal(r[:,10:],p[:,10:]),'sites/charts changed'
    assert np.array_equal(r[r[:,2]<110],p[p[:,2]<110]),'lowland terrain changed'
assert np.max(b[:,0]/a[:,0])<.88 and np.max(b[:,1]/a[:,1])<.68,'meter-scale facet steps remain'
assert np.min(b[:,3]/a[:,3])>.87 and abs(a[:,2:]-b[:,2:]).max()<.04,'overall cliff aspect changed'
print('Selective metre-scale smoothing without changing any source point, chart, drainage or painted colour.')
