"""Reject fluting that fills every exposed wall. The pyroclastic scree and
crumbling contacts remain ragged; weathered blocks between them form flatter,
independently oriented surfaces. Measure the REAL triangle field in metre cells.
"""
from pathlib import Path
import sys
import numpy as np

def facets(path):
    p=[];normals=[]
    for suffix in ('North','South'):
        with np.load(path/f'SM_Brabant{suffix}.npz') as mesh:
            q=mesh['p'][mesh['t']];x,y,z=q.mean(1).T
            q=q[(x>-120)&(x<445)&(y<1000)&(z>184)&(z<485)]
            v=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);p.append(q.mean(1))
            normals.append(v/np.linalg.norm(v,axis=1)[:,None])
    x,y,z=np.vstack(p).T
    return np.c_[x,y+.8*z],np.vstack(normals)


def measure(path):
    coords,n=facets(path)
    results=[]
    for scale in (18,30):
        _,idx=np.unique(np.floor(coords/scale).astype(int),axis=0,return_inverse=True)
        idx=idx.ravel();num=np.bincount(idx)
        v=np.stack([np.bincount(idx,weights=k)/num for k in n.T],axis=1)
        visible=(num>scale**2*.28)&(v[:,1]<-.44)&(v[:,2]<.58)
        aligned=np.linalg.norm(v[visible],axis=1)
        results.append(np.percentile(aligned,[10,50,90,95]))
    return np.asarray(results)

if __name__=='__main__':
    a,b=measure(Path(sys.argv[1]))
    print('18/30 m coherence P10 P50 P90 P95',a.round(3),b.round(3))
    assert .53<a[0]<.731 and .57<b[0]<.704,'weathered debris, fractures and ledges lost'
    assert .899<a[2]<.98 and .832<b[2]<.98,'entire cliff still corrugated at 18-30 m'
    assert a[3]-a[0]>.206 and b[3]-b[0]>.19,'rock hierarchy too uniform'
