"""Independent readback: validate an opaque 4-influence character packet and its atlas."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def check(path):
    assert path.is_file(), f'{path.stem} has no fitted, weighted character packet'
    with np.load(path,allow_pickle=False) as data:
        d = {k:data[k] for k in data.files}
    p, t, n, uv, s, w, j, b, parent, pivot = (d[k] for k in 'p tri n uv surface weight joint bones parent pivot'.split())
    N, M, B = len(p),len(t),len(b)
    assert b.dtype.kind=='U' and 50 < B < 200 and len(set(b))==B and list(b[:2])==['Root','pelvis']
    assert parent[0]==-1 and (parent[1:]>=0).all() and (parent<np.arange(B)).all() and not pivot[0].any()
    spec={'p':('f4',N,3),'tri':('u4',M,3),'n':('f4',N,3),'uv':('f4',N,2),'albedo':('f4',N,3),'rough':('f4',N),'surface':('u1',N),'weight':('u1',N,4),'joint':('u1',N,4),'parent':('i4',B),'pivot':('f4',B,3)}
    assert set(d)==set(spec)|{'bones'}
    for key,(dtype,*shape) in spec.items():
        x=d[key]
        assert x.dtype==np.dtype('<'+dtype) and x.shape==tuple(shape) and np.isfinite(x).all(),key
    assert p[:,2].min()==0 and 1.48<p[:,2].max()<2.12 and t.max()<N and len(np.unique(t))==N
    assert s.max()<=7 and not np.ptp(s[t],axis=1).any() and {0,1,2,3,4,5}.issubset(set(s))
    assert np.allclose(np.linalg.norm(n,axis=1),1,atol=2e-6)
    for key in ['albedo','rough','uv']:
        assert d[key].min()>=0 and d[key].max()<=1
    assert np.ptp(uv[t],axis=1).max()<.31
    a,c,e=p[t].astype('d').transpose(1,0,2)
    fn=np.cross(c-a,e-a)
    assert np.linalg.norm(fn,axis=1).min()>1e-12
    assert np.einsum('ij,ikj->ik',fn,n[t]).min()>0
    assert np.all(w.sum(1)==255) and np.all(w[:,1:]<=w[:,:-1]) and j.max()<B
    for k in range(1,4):
        assert not (((j[:,:k]==j[:,k,None]).any(1)) & (w[:,k]>0)).any()
    _,idx,inv=np.unique(p,axis=0,return_index=True,return_inverse=True)
    assert np.array_equal(w[idx[inv]],w) and np.array_equal(j[idx[inv]],j)
    for side,sign in [('l',-1),('r',1)]:
        for bone in ['upperarm','lowerarm','hand','thigh','calf','foot','eye','index_03','middle_03','ring_03','pinky_03','thumb_03']:
            i=list(b).index(bone+'_'+side)
            assert pivot[i,1]*sign>0 and (w[j==i]>0).any(),b[i]
        eyes=(s==5)&(p[:,1]*sign>0)
        assert eyes.sum()>100 and p[eyes,0].mean()>pivot[list(b).index('head'),0]
    with Image.open(path.with_name('T_'+path.stem+'.png')) as im:
        assert im.mode=='RGB' and im.size in [(2048,2048),(4096,4096)] and np.std(np.asarray(im))>8
    print(path.stem, N, 'vertices', M, 'triangles', B, 'bones', N-len(idx), 'coincident vertices', 'PASS')


if __name__=='__main__':
    for file in sys.argv[1:] or ['art/Senn.npz','art/Neri.npz']:
        check(Path(file))
