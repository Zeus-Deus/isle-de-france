"""The extra silhouette detail must consist of nondegenerate, rooted thickets.
The 1.5 M triangle art budget for the base DEM build is unchanged; the native
Nanite detail pass has its own budget. No authored slope moves in this pass.
"""
from pathlib import Path
import sys,numpy as np
root=Path(sys.argv[1]); coarse=root/'massif'/'canopy-scaffold.npz';fine=root/'massif'/'out'/'SM_BrabantCanopy.npz'
assert coarse.exists(),'scaffold was not preserved'
with np.load(coarse) as c,np.load(fine) as f:
    assert len(c['t'])==435000 and len(c['t'])<len(f['t'])<=2800000
    t,p,uv,n,tint=[f[key] for key in ('t','p','uv','n','c')]
    assert np.isfinite(p).all() and np.isfinite(uv).all() and np.allclose(np.linalg.norm(n,axis=1),1.,atol=.002)
    assert (tint[:,:3].max()<1 and tint[:,:3].min()>0 and (tint[:,1]>tint[:,0]).mean()>.87)
    assert len(np.unique(t))==len(p) and t.max()==len(p)-1
    assert (p[:,2]>.1).all() and p[:,1].min()>250
    tri=p[t];fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);dot=np.einsum('ij,ij->i',fn,n[t].mean(axis=1))
    assert dot.min()>0 and np.linalg.norm(fn,axis=1).min()>1e-5
    du=uv[t[:,1]]-uv[t[:,0]];dv=uv[t[:,2]]-uv[t[:,0]]
    assert np.abs(du[:,0]*dv[:,1]-dv[:,0]*du[:,1]).min()>1.e-10
    centers=c['p'][c['t'].reshape(-1,60)].mean(axis=1)
    final=p[t[:len(c['t'])].reshape(-1,60)].mean(axis=1)
    assert abs(final-centers).max()<.002, 'prior crown anchors changed'
    print(len(centers),'original anchors,',len(t),'native canopy triangles with correct orientation, charts and pigment')
