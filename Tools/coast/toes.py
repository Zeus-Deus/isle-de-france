"""Locally stitch sub-centimetre tread geometry into the existing kilometre-wide beach.

The high resolution is needed in the trail, not under every offshore triangle. Preserve
all boundary vertices at the existing grid spacing; do not layer a floating decal mesh.
"""
import numpy as np
from scipy.spatial import Delaunay, cKDTree
import terrain


def stitch(p,tri,uv,aux,xs,shore,dune):
    n=len(p); m=len(shore); rng=np.random.default_rng(413459)
    cells=np.ones((len(xs)-1,m-1),bool); patches=[]; chunks=[]; fields=[]
    xx,yy=np.mgrid[-.179:.18:.00585,-.136:.137:.00585]
    sample=np.stack([xx.ravel(), yy.ravel()],axis=1)
    for cx,cy,r,side,depth in terrain.old_tracks():
        u=cy-terrain.coast(cx); ix=np.searchsorted(xs,[cx-.182,cx+.182]);iy=np.searchsorted(shore,[u-.214,u+.214])
        x0,x1=int(ix[0]-1),int(ix[1]);y0,y1=int(iy[0]-1),int(iy[1]);assert cells[x0:x1,y0:y1].all()
        cells[x0:x1,y0:y1]=False
        a,b=np.mgrid[x0:x1+1,y0:y1+1];old=(a*m+b).ravel()
        original=np.column_stack([xs[a.ravel()],shore[b.ravel()]])
        dx,dy=(sample+rng.uniform(-.00138,.00138,sample.shape)).T
        x=cx+dx*np.cos(r)-dy*np.sin(r);y=cy+dx*np.sin(r)+dy*np.cos(r);s=y-terrain.coast(x)
        near=cKDTree(original).query(np.column_stack([x,s]),workers=1)[0]
        ok=(x>xs[x0]+.0035)&(x<xs[x1]-.0035)&(s>shore[y0]+.0035)&(s<shore[y1]-.0035)&(near>.00335)
        x,y,s,dx,dy=[q[ok] for q in (x,y,s,dx,dy)]
        xy=np.vstack([original,np.column_stack([x,s])]);ids=np.concatenate([old,np.arange(n,n+len(x))]);n+=len(x)
        ts=Delaunay(xy-xy[0]).simplices
        assert np.unique(ts).size==len(ids)
        patches.append(ids[ts])
        z=terrain.sand(x,y)+dune(x,y)*terrain.smooth(.6,3,s)*(1.-terrain.smooth(7,13,s))
        z+=terrain.footfall(dx,dy,side)*depth
        chunks.append(np.stack([x,y,z],axis=1));fields.append(np.column_stack([s,terrain.surfbar(x)]))
    pos=np.vstack([p,*chunks]);triangles=np.vstack([tri.reshape(-1,2,3)[cells.ravel()].reshape(-1,3),*patches]);data=np.vstack([aux,*fields])
    print('Local tracks',n-len(p),'extra terrain vertices; no overlapping surface',flush=True)
    return pos,triangles,pos[:,:2],data
