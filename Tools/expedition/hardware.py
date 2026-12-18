"""Small hard-surface parts. Authoring is right-footed metres, X faces the landscape,
Y runs to the player's right, Z is up. The workshop reverses face order at import.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from assets import mesh

def basis(v):
    z=np.asarray(v,float);z=z/np.linalg.norm(z)
    u=np.array([1.,0.,0.]) if abs(z[0])<.9 else np.array([0.,1.,0.])
    y=np.cross(z,u);y/=np.linalg.norm(y);return np.stack([np.cross(y,z),y,z])

def srgb(hexcode):
    a=np.array([int(hexcode[i:i+2],16)/255. for i in [0,2,4]])
    return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)

class Kit:
    def __init__(self):self.parts=[];self.N=0
    def write(self,assets,name,mat='M_SurveyMetal',nanite=False,collision=False):
        p,t,uv,aux,c=[np.vstack(x) for x in zip(*self.parts)]
        assets.add(name,mat,p,t,uv,aux,c,nanite=nanite,collision=collision)
    def add(self,p,t,col,uv=None,density=1.):
        points=np.asarray(p).reshape(-1,3)
        n=len(points);text=np.zeros((n,2)) if uv is None else np.asarray(uv).reshape(-1,2)
        if isinstance(col[0],str):
            shade,rough,metal,grain=col
            c=np.tile(np.r_[srgb(shade),rough],(n,1));c[:,:3]*=np.asarray(density).reshape(-1,1)
            v=np.tile([metal,grain],(n,1))
        else:c,v=col
        self.parts.append((points,t+self.N,text,v,c));self.N+=n
    def turn(self,at,angles,start=0):
        rot=Rotation.from_euler('xyz',angles,degrees=True)
        for p,*_ in self.parts[start:]:p[:]=rot.apply(p-at)+at
    def sheet(self,f,pixels=(23,21),col=('ffffff',.72,0.,0.),u=(0,0,1,1),orient=1):
        x,y=np.meshgrid(*[np.linspace(0,1,n) for n in pixels],indexing='ij')
        p=np.stack(np.broadcast_arrays(*f(x,y)),axis=-1)
        t=mesh.grid(*x.shape);uv=np.stack([u[0]+x*(u[2]-u[0]),u[1]+y*(u[3]-u[1])],-1)
        self.add(p,t if orient==1 else t[:,[0,2,1]],col,uv)
    def box(self,o,d,r,col,turn=None,N=4):
        # Sample the boundary of the shrunken box, then sweep across the
        # roundovers. The centre faces stay planar right up to each seam.
        o=np.array(o);h=np.array(d)*.5;r=max(.00001,min(r,min(h)*.98));s=h-r
        q=np.linspace(0,1,N);i0=len(self.parts)
        for k in range(3):
            a=(k+1)%3;b=(k+2)%3
            xs=[np.r_[-s[i]-r*q[::-1],s[i]+r*q]for i in [a,b]]
            x,y=np.meshgrid(*xs,indexing='ij');T=mesh.grid(*x.shape)
            for side in (-1,1):
                p=np.zeros((*x.shape,3));p[...,a]=x;p[...,b]=y;p[...,k]=side*h[k]
                core=np.clip(p,-s,s);normal=(p-core)/np.linalg.norm(p-core,axis=-1,keepdims=True)
                surface=core+r*normal
                edge=1.+.22*(np.abs(normal).sum(2)-1.)
                self.add(surface+o,T if side>0 else T[:,[0,2,1]],col,np.stack([x,y],-1)*11,edge)
        if turn is not None:self.turn(o,turn,i0)
    def lathe(self,o,axis,profile,col,seg=36,grip=0):
        radius=np.array(profile)[:,1];d=np.array(profile)[:,0]
        l,angle=np.meshgrid(d,np.linspace(0,np.pi*2,seg+1),indexing='ij')
        radius=radius[:,None]*(1.+grip*np.cos(angle*(seg//4)))
        p=np.stack([radius*np.cos(angle),radius*np.sin(angle),l],-1)@basis(axis)+o
        self.add(p,mesh.grid(*l.shape)[:,[0,2,1]],col,np.stack([angle*.32,l*13],-1))
    def shaft(self,a,b,r,col,end=None,n=18,grip=0):
        v=np.asarray(b)-a;d=np.linalg.norm(v);s=end if end is not None else r
        f=min(d*.21,r*.14,s*.14)
        self.lathe(a,v,[(0,.00001),(0,r-f),(.5*f,r-.103*f),(f,r),(d-f,s),(d-.5*f,s-.103*f),(d,s-f),(d,.00001)],col,n,grip)
    def cord(self,points,r,col,n=9,s=6,width=1.):
        path=CubicSpline(np.arange(len(points)),points)
        steps=np.linspace(0,len(points)-1,(len(points)-1)*s+1);p=path(steps);direction=mesh.unit(path(steps,1))
        v=[basis(direction[0])[0]]
        for z in direction[1:]:
            u=v[-1]-np.dot(v[-1],z)*z;v.append(u/np.linalg.norm(u))
        v=np.array(v);w=np.cross(direction,v)
        a=np.linspace(0,np.pi*2,n+1)[None,:,None];circle=np.cos(a)*v[:,None,:]+np.sin(a)*w[:,None,:]*width
        u,t=np.meshgrid(steps,np.linspace(0,1,n+1),indexing='ij')
        self.add(p[:,None,:]+circle*np.asarray(r).reshape(-1,1,1),mesh.grid(*u.shape)[:,[0,2,1]],col,np.stack([t,u],-1))
