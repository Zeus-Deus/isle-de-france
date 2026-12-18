"""Continue the native water grid outside the original west-facing bay.
A zero-level ocean all the way to the horizon. Extend without a second height
field or T-junction where the coast moves. Pass in the same source art directory
used to make the coast, not cooked uassets. All distances in metres.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets,load,mesh
from terrain import smooth,surfbar


def outer(lib,reference):
    p,_=load(reference/'SM_Sea.bin')
    # The wet-strip splice removes some points inside its rectangle; the
    # complete boundary still shares a monotonic along-shore parameter.
    edges=[]
    for mask,dim in [(p[:,1]==-12000.,0),(p[:,0]==5000.,1),(p[:,12]==np.float32(2.3),0),(p[:,0]==-5000.,1)]:
        e=p[mask][:,[0,1,2,12,13]].astype(float);edges.append(e[np.argsort(e[:,dim])])
    assert list(map(len,edges))==[1680,574,1680,574]
    # Rectangular collars. One edge starts with .08 m intervals in the
    # inner bay and still meets the 12 km patch on the ocean side.
    far=75800.
    north=np.r_[0.,np.geomspace(1.,186.,14),np.geomspace(267.,far-148.,84)]
    east=np.r_[0.,np.geomspace(13.,far-5000.,73)]
    south=np.r_[0.,np.geomspace(40.,far-12000.,71)]
    z=lambda x,y:-np.maximum(0.,np.hypot(x,y)-1200.)**2/(2*6371000.)
    coords=[];faces=[]
    def add(x,y,d,b,existing=None):
        x,y,d,b=np.broadcast_arrays(x,y,d,b)
        q=np.stack([x,y,z(x,y),d,b],-1)
        if existing is not None:q[:,0]=existing
        f=mesh.grid(*x.shape);pts=q.reshape(-1,5)
        tri=pts[f,:2];ab=tri[:,1]-tri[:,0];ac=tri[:,2]-tri[:,0];w=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
        if w[0]<0:f=f[:,::-1];w=-w
        assert min(w)>0
        faces.append(f+sum(map(len,coords)));coords.append(pts)
    for i,edge in enumerate(edges):
        x,y,h,d,b=[k[:,None]for k in edge.T]
        if i==0:add(x,y-south,y-south,b,edge)
        if i==2:
            # Keep high islands dry. Turn the offset back to an offshore
            # coordinate only well inland, beyond the original walking grid.
            q=y+north+(148.-y)*smooth(0.,408.,north)
            add(x,q,d-north,b,edge)
        if i==1 or i==3:
            side=1. if i==1 else -1.
            add(x+side*east,y,d-east,b,edge)
            for k,delta in [(0,-south),(2,north)]:
                X=x[0]+side*east[:,None];Y=y[-1]+delta+(148.-y[-1])*smooth(0.,408.,delta) if k==2 else y[0]+delta
                add(X,Y,(d[-1] if k==2 else d[0])-east[:,None]-abs(delta),b[0])
    q=np.vstack(coords);xy=q[:,:2]
    normal=mesh.unit(np.c_[xy/6371000.,np.ones(len(q))]);lib.add('SM_Swell','M_WestPass',q[:,:3],np.vstack(faces),uv=xy,uv1=q[:,3:],n=normal)

if __name__=='__main__':
    out=Assets(sys.argv[1]);outer(out,Path(sys.argv[2]));out.commit()
