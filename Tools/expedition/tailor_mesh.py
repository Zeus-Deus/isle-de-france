"""Pattern cutting, seam-safe packing, and sweep tools. Units: metres."""
import numpy as np
from numpy import pi,cos,sin
from scipy.interpolate import CubicSpline


# Insets inside 2048-square atlas; reserve at least 12 texels around every sample.
TILES={'skin':(16,16,992,992),'eye':(1040,16,480,480),'hide':(1552,16,480,480),
       'hair':(1040,528,480,480),'thread':(1552,528,480,480),'wax':(16,1040,992,992),
       'cloth':(1040,1040,992,992),'ivory':(1976,952,24,24)}


def asuv(tile,u,v):
    x,y,a,b=TILES[tile]
    return np.stack(np.broadcast_arrays(x+a*np.clip(u,0,1),y+b*np.clip(v,0,1)),-1)/2048


def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-16)


def swatch(rgb):
    a=np.asarray(rgb)/255.
    return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)


def tri(q):
    return np.vstack((q[:,[0,1,2]],q[:,[0,2,3]]))


def edges(q):
    return np.vstack([q[:,[i,(i+1)%q.shape[1]]] for i in range(q.shape[1])])


def compact(p,q,*channels):
    ids,inv=np.unique(q.ravel(),return_inverse=True)
    return (p[ids],inv.reshape(q.shape),*(f[ids] for f in channels))


def refine(p,q,*channels,roundness=.7):
    """Split welded quads with a mild cubic mask. Keep cut boundaries stable."""
    v=np.hstack((p,*channels))
    e,inv,n=np.unique(np.sort(edges(q),axis=1),axis=0,return_inverse=True,return_counts=True)
    ids=inv.reshape(4,len(q)).T
    centers=v[q].mean(1);m=v[e].mean(1)
    adj=np.zeros_like(m);np.add.at(adj,ids.ravel(),np.repeat(centers,4,0))
    smooth=np.zeros_like(v); np.add.at(smooth,e.ravel(),np.repeat(m,2,0))
    deg=np.maximum(1,np.bincount(e.ravel(),minlength=len(v)))[:,None]
    avg=np.zeros_like(v);np.add.at(avg,q.ravel(),np.repeat(centers,4,0))
    new=(avg/deg+2*smooth/deg-3*v)/deg
    new[e[n==1]]=0
    m[n==2]+=(adj[n==2]-2*m[n==2])*.25*roundness
    c=np.arange(len(q))+len(v)+len(m);ids+=len(v)
    qq=np.vstack([np.column_stack((q[:,i],ids[:,i],c,ids[:,i-1])) for i in range(4)])
    values=np.vstack((v+new*roundness,m,centers))
    return (values[:,:3],qq,*np.split(values[:,3:],np.cumsum([f.shape[1] for f in channels])[:-1],axis=1))


def normals(p,t):
    a,b,c=p[t].transpose(1,0,2)
    f=np.cross(b-a,c-a);n=np.zeros_like(p)
    for i in range(3):np.add.at(n,t[:,i],f)
    return unit(n)


def add(a,p,t,w,color,surface,rough,uv=None,flip=False):
    if isinstance(w,str):w=a.one(w)
    p=np.asarray(p,dtype=float);shape=p.shape[:-1];sz=p.size//3
    if uv is None:uv=asuv('ivory',.5,.5)
    def chan(v,n):return np.broadcast_to(v,(*shape,n)).reshape(sz,n)
    weight=chan(w,len(a.names))
    if t.shape[1]==4:t=tri(t)
    if flip:t=t[:,::-1]
    a.pieces.append((p.reshape(-1,3),t,weight,chan(color,3),np.full(sz,surface),
                     np.broadcast_to(rough,shape).reshape(-1),chan(uv,2)))


def grid(a,p,w,color,surface=2,rough=.72,tile='cloth',flip=False,uv=None):
    """Each row is a path. Numeric outside = tangent along row cross tangent along column."""
    m,n=p.shape[:2];idx=np.arange(m*n).reshape(m,n)
    q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],2).reshape(-1,4)
    if uv is None:
        # A tiny solid-colour piece still gets a real tangent frame. Do not
        # stretch a whole chart's mip chain across a single hem segment.
        tile=tile or 'ivory'
        scale=min(1.,232/TILES[tile][2])
        uv=asuv(tile,np.linspace(0,min(1.,(n-1)*scale),n)[None,:],
                np.linspace(min(1.,(m-1)*scale),0,m)[:,None])
    add(a,p,q,w,color,surface,rough,uv,flip)
    return p


def loop(n):
    return np.linspace(-pi,pi,n+1)


def sphere(a,center,radii,w,color,surface,rough,n=14,m=8,axes=None):
    t=loop(n)[None,:];b=np.linspace(-pi/2,pi/2,m+1)[:,None]
    d=np.stack(np.broadcast_arrays(cos(t)*cos(b),sin(t)*cos(b),sin(b)),2)*radii
    if axes is not None:d=d@axes
    return grid(a,center+d,w,color,surface,rough,None)


def path(pts,n):
    s=np.linalg.norm(np.diff(pts,axis=0),axis=-1).cumsum();s=np.r_[0,s]/s[-1]
    return CubicSpline(s,pts)(np.linspace(0,1,n))


def thread(a,line,radius,w,color,surface=2,rough=.72,n=6,closed=False,tile=None):
    p=np.asarray(line);d=unit(np.gradient(p,axis=0))
    if closed:d[0]=d[-1]=unit(d[0]+d[-1])
    e=np.eye(3)[np.argmin(np.max(abs(d),axis=0))]
    u=unit(np.cross(d,e));v=np.cross(d,u)
    if not closed and np.any(np.sum(u[1:]*u[:-1],1)<.25):
        for k in range(1,len(d)):
            u[k]=unit(np.cross(v[k-1],d[k]));v[k]=np.cross(d[k],u[k])
    t=loop(n)[None,:,None]
    q=p[:,None]+np.asarray(radius).reshape(-1,1,1)*(cos(t)*u[:,None]+sin(t)*v[:,None])
    if not isinstance(w,str) and w.ndim==2:w=w[:,None]
    return grid(a,q,w,color,surface,rough,tile)


def save(a,out):
    p,t,w,c,s,r,uv=zip(*a.pieces)
    offsets=np.cumsum([0]+[len(q) for q in p[:-1]])
    t=np.vstack([q+i for q,i in zip(t,offsets)])
    p=np.vstack(p).round(8).astype('<f4');w=np.vstack(w)
    # Collapse the longitudinal seam only for computing normals and influences.
    _,first,inv=np.unique(p,axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel();ip=p[first].astype('d')
    f=ip[inv[t]];cross=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);ok=np.linalg.norm(cross,axis=1)>2.e-11
    t=t[ok];cross=cross[ok]
    n=normals(ip,inv[t])[inv]
    # A sharp crease (e.g. cut cuff or a nail groove) can turn a shading normal inward.
    # Split those corners only, retaining the exact original influences and UV.
    i,k=np.where(np.einsum('ij,ikj->ik',unit(cross),n[t])<.04)
    old=t[i,k];t[i,k]=np.arange(len(i))+len(p)
    n=np.vstack((n,unit(cross[i])))
    remap,flat=np.unique(t.ravel(),return_inverse=True)
    mapping=np.r_[np.arange(len(p)),old][remap]
    t=flat.reshape(-1,3)
    w=w[first[inv[mapping]]]
    if np.min(w.sum(1))<=0:raise ValueError('Unweighted geometry')
    j=np.argsort(-w,axis=1,kind='stable')[:,:4];ws=np.take_along_axis(w,j,1)
    raw=ws*255/ws.sum(1)[:,None];q=np.floor(raw).astype(int)
    order=np.argsort(q-raw,axis=1,kind='stable')
    ii,kk=np.where(np.arange(4)[None,:]<(255-q.sum(1))[:,None]);q[ii,order[ii,kk]]+=1
    j[q==0]=0
    result=dict(p=p[mapping],tri=t.astype('<u4'),n=n[remap].astype('<f4'),uv=np.vstack(uv)[mapping].astype('<f4'),
                albedo=swatch(np.clip(np.vstack(c)[mapping],0,255)).astype('<f4'),rough=np.hstack(r)[mapping].astype('<f4'),
                surface=np.hstack(s)[mapping].astype('u1'),joint=j.astype('u1'),weight=q.astype('u1'),bones=np.array(a.names),
                parent=np.array(a.parents,'<i4'),pivot=np.array([a.J[k] for k in a.names],'<f4'))
    print(a.name,len(mapping),len(t),'tris by surface:',np.bincount(result['surface'][t[:,0]]),'singulars omitted:',(~ok).sum(),'sharp corners:',len(old))
    np.savez_compressed(out/(a.name+'.npz'),**result)
