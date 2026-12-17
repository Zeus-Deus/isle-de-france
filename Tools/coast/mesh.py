"""Transfer sculpted indexed surfaces without DCC axis/colour conversions."""
from pathlib import Path
import struct
import numpy as np


def unit(v):
    n=np.sqrt(np.einsum('ij,ij->i',v,v))
    return v / np.maximum(n[:,None],1.e-25)


def accum(N,t,v):
    q=np.zeros((N,3),np.float32)
    for i in range(3):
        for k in range(3): q[:,k]+=np.bincount(t[:,i],v[:,k],minlength=N)
    return q


def encode(file,p,t,n=None,uv=None,uv1=None,c=None):
    p=np.asarray(p,dtype=np.float32); t=np.asarray(t,dtype=np.int32)
    N=len(p)
    if N<3 or p.shape!=(N,3) or t.ndim!=2 or t.shape[1]!=3 or t.size==0 or t.max()>=N or t.min()<0:
        raise ValueError(f'Bad mesh: {file}')
    uv=np.asarray(p[:,:2] if uv is None else uv,dtype=np.float32)
    v=np.empty((N,18),'<f4');v[:,:3]=p
    a=p[t[:,0]]; e=p[t[:,1]]-a; f=p[t[:,2]]-a
    fn=np.cross(e,f)
    good=np.sum(fn*fn,axis=1)>1.e-25
    if not good.all(): t=t[good];e=e[good];f=f[good];fn=fn[good]
    if len(t)==0:raise ValueError(f'Zero-area mesh {file}')
    n=unit(accum(N,t,fn) if n is None else np.asarray(n,np.float32))
    n[np.sum(n*n,axis=1)<.25]=(0,0,1)
    v[:,3:6]=n
    du=uv[t[:,1]]-uv[t[:,0]];dv=uv[t[:,2]]-uv[t[:,0]]
    factor=np.sign(du[:,0]*dv[:,1]-dv[:,0]*du[:,1])[:,None]
    tan=accum(N,t,unit((e*dv[:,1:2]-f*du[:,1:2])*factor))
    tan-=n*np.einsum('ij,ij->i',n,tan)[:,None]
    bad=np.sum(tan*tan,axis=1)<1.e-10
    if bad.any():
        base=np.zeros((bad.sum(),3),np.float32);base[:,0]=1;base[np.abs(n[bad,0])>.9]=[0,1,0]
        tan[bad]=base-n[bad]*np.sum(base*n[bad],axis=1)[:,None]
    tan=unit(tan); v[:,6:9]=tan
    bitan=accum(N,t,unit((f*du[:,:1]-e*dv[:,:1])*factor))
    v[:,9]=np.where(np.einsum('ij,ij->i',np.cross(n,tan),bitan)<0,-1.,1.)
    v[:,10:12]=uv;v[:,12:14]=0 if uv1 is None else uv1;v[:,14:]=1 if c is None else np.clip(c,0,1)
    if not np.isfinite(v).all():raise ValueError(f'Non-finite mesh: {file}')
    with Path(file).open('wb') as out:
        out.write(struct.pack('<IIII',0x314d5349,N,len(t),0));v.tofile(out);t.astype('<u4').tofile(out)
    return N,len(t)


def grid(nx,ny):
    k=np.arange(nx*ny,dtype=np.int32).reshape(nx,ny)[:-1,:-1].ravel()
    return (k[:,None]+np.array([0,ny,ny+1,0,ny+1,1],np.int32)).reshape(-1,3)


def from_npz(file,out,mirror=False):
    with np.load(file, allow_pickle=False) as data:
        args={k:data[k] for k in ('p','t','n','uv','uv1','c') if k in data}
    if mirror:
        args['p'][:,1]*=-1; args['n'][:,1]*=-1; args['t']=args['t'][:,[0,2,1]]
    return encode(out,**args)
