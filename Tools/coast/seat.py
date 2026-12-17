"""Roll the open bottoms of scanned reef flats below the authored beach.

Every UV-split vertex belonging to the same stone position must move together.
Use surface geodesics: a cliff overhang can be close to the open rim in space
without being close over the surface. Keep the survey anchors and ridge tops.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import mesh

def seat(p,t,n,kind):
    if kind not in ('Reef','Basalt'):return p,n
    q,k=np.unique(p,axis=0,return_inverse=True)
    f=k[t];other=np.roll(f,-1,1)
    pair=np.minimum(f,other)*len(q)+np.maximum(f,other)
    e,c=np.unique(pair.ravel(),return_counts=True);a=e//len(q);b=e%len(q)
    rim=np.unique(np.r_[a[c==1],b[c==1]])
    assert len(rim)>150 and c.max()==2, 'expected a scanned perimeter'
    length=np.linalg.norm(q[a]-q[b],axis=1)
    graph=coo_matrix((length,(a,b)),shape=(len(q),len(q))).tocsr()
    basalt=kind=='Basalt';width=.63 if basalt else 2.67
    d=dijkstra(graph,directed=False,indices=rim,limit=1.65*width,min_only=True)
    x,y,z=q.T
    # A wider, softer roll on the seaward shelf than on the small plates.
    # Modulate closure distance and chip the lower contour, never the UVs.
    w=width*(1.+.093*np.sin(2.1*y+4.8*x)+.129*np.sin(3.21*x-1.6*y))
    a=np.clip(d/w,0.,1.);ease=(1.-a)**2*(1.+2.*a)
    chip=np.sin(18.*x-4.*y)*np.cos(21.*y+15.*x)+.54*np.sin(47.*x-39.*y)
    depth=(.64 if basalt else .87)*ease*(1.+.072*a*chip)
    out=q.copy();out[:,2]-=depth
    aa=out[f[:,0]];bb=out[f[:,1]];cc=out[f[:,2]]
    norm=mesh.unit(mesh.accum(len(q),f,np.cross(bb-aa,cc-aa)))
    mix=np.clip(7.7*ease[k],0.,1.)[:,None]
    adjusted=mesh.unit(n*(1.-mix)+norm[k]*mix)
    return out[k],adjusted

if __name__=='__main__':
    from scrub import unpack
    root=Path(sys.argv[1])
    for key,label in (('coast_rocks_03','Reef'),('coast_land_rocks_02','Basalt')):
        v,t,n,uv=next(unpack(root/'source',key));v,n=seat(v,t,n,label)
        print(label,mesh.encode(root/'compiled'/f'SM_{label}0.bin',v,t,n,uv))
