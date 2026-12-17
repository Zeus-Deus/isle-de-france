"""A fine crest band in local coordinates; preserve the true horizon and eye height.
Use each alongshore column's own breaker position to avoid coarse tessellation or
spending most of the triangles far offshore. March from the shelf out to the open ocean.
"""
import numpy as np
import mesh,terrain


def swash_grid(xx,col):
    """Splice a fine, continuous wet strip into the existing long range grid.
    Reuse every outside position. Join different sample counts by marching the
    two edges together, including at the four corners; no T-junctions or decal.
    """
    nx,nz=col.shape
    x0,x1=np.searchsorted(xx,[-10.6,10.6]);z0,z1=np.searchsorted(col[0],[-5.96,1.51])
    assert np.all(col[:,z0:z1+1]==col[0,z0:z1+1])
    keep=np.ones((nx,nz),bool);keep[x0+1:x1,z0+1:z1]=False
    coord=np.c_[np.repeat(xx,nz),col.ravel()][keep.ravel()]
    old=np.cumsum(keep.ravel(),dtype=np.int32).reshape(nx,nz)-1
    outside=np.ones((nx-1,nz-1),bool);outside[x0:x1,z0:z1]=False
    tris=mesh.grid(nx,nz).reshape(nx-1,nz-1,2,3)[outside].reshape(-1,3)
    outer=old.ravel()[tris]
    def interior(a,b,pitch):
        a+=.054;b-=.054
        return np.linspace(a,b,int(np.ceil((b-a)/pitch))+1)
    U=interior(xx[x0],xx[x1],.0198);V=interior(col[0,z0],col[0,z1],.0204)
    mid=np.arange(len(U)*len(V),dtype=np.int32).reshape(len(U),len(V))+len(coord)
    inner=np.stack(np.meshgrid(U,V,indexing='ij'),axis=-1).reshape(-1,2)
    faces=mesh.grid(len(U),len(V))+len(coord)
    join=[]
    def seam(left,right,axis):
        # Both polylines run anticlockwise; the ocean is the outer boundary.
        a,b=axis*coord[left,abs(axis)-1],axis*inner[right-len(coord),abs(axis)-1]
        i=j=0
        while i<len(left)-1 or j<len(right)-1:
            if j==len(right)-1 or (i<len(left)-1 and a[i+1]+a[i] < b[j+1]+b[j]):
                join.append((left[i],left[i+1],right[j]));i+=1
            else:
                join.append((left[i],right[j+1],right[j]));j+=1
    seam(old[x0:x1+1,z0],mid[:,0],1)
    seam(old[x1,z0:z1+1],mid[-1,:],2)
    seam(old[x0:x1+1,z1][::-1],mid[::-1,-1],-1)
    seam(old[x0,z0:z1+1][::-1],mid[0,::-1],-2)
    print('Local swash patch',len(U),len(V),'samples;',len(join),'transition triangles')
    return *np.vstack((coord,inner)).T,np.vstack((outer,faces,np.asarray(join,dtype=np.int32)))


def build(d,axis):
    xx=axis([-5000,(-880,48),(-266,6.6),(-137,1.9),(-66,.51),(-27,.31),(27,.083),(66,.31),(137,.51),(266,1.9),(880,6.6),(5000,48)])
    # The band is offset from each column's actual shelf boundary. Keep explicit
    # end lines at each resolution transition; no overlaid ribbon and no z-fight.
    layer=terrain.surfbar(xx[:,None]);crest=axis([-17,(17,.4)])[None,:]-layer
    def cross(a,b,n): return a+(b-a)*np.linspace(0,1,n,endpoint=False)[None,:]
    # First ocean-side group: 65-92 m swell. Several points on the front
    # AND back of each group prevent a single giant plane across a trough.
    distant=axis([-12000,(-5000,400),(-1600,96),(-810,23),(-550,10),(-351,5.5)])[:-1]
    shallow=axis([-118,(-34,1.22),(-7,.31),(-2,.13),(2.3,.055)])
    col=np.concatenate((np.broadcast_to(distant,(len(xx),len(distant))),cross(-351.,crest[:,0:1],43),crest,
                        cross(crest[:,-1:],-118.,18)[:,1:],np.broadcast_to(shallow,(len(xx),len(shallow)))),axis=1)
    assert np.min(np.diff(col,axis=1))>.005
    x,a,t=swash_grid(xx,col)
    y=a+terrain.coast(np.clip(x,-850,850))*(1-terrain.smooth(280,860,-a))
    z=-np.maximum(0.,np.hypot(x,y)-1200.)**2/(2*6371000)
    p=np.column_stack((x,y,z));aux=np.column_stack((a,terrain.surfbar(x)))
    print('Water',mesh.encode(d/'SM_Sea.bin',p,t,uv=p[:,:2],uv1=aux),flush=True)

if __name__=='__main__':
    from pathlib import Path
    from geology import axis
    import sys
    build(Path(sys.argv[1]),axis)
