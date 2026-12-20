"""Closed section lofts. Millimetres; pigment recipes are given in sRGB bytes."""
import numpy as np
from numpy import sin, cos, pi
from assets import mesh


def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)


def frame(path):
    axis=unit(np.gradient(path,axis=0))
    pole=np.eye(3)[np.argmin(np.max(abs(axis),axis=0))]
    u=unit(np.cross(pole,axis))
    return u,np.cross(axis,u)


class Sculpt:
    def __init__(self):
        self.parts=[]
        self.rig=(1,0)
        self.rng=np.random.default_rng(3584)

    def loft(self,p,paint,rough=.49,repeat=(1.,1.),plate=False):
        m,n=p.shape[:2]
        # Duplicate the chart meridian only. The end plate shares a pole.
        points=np.vstack([np.concatenate((p,p[:,:1]),1).reshape(-1,3),p[0].mean(0),p[-1].mean(0)])
        u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,m))
        uv=np.vstack([np.c_[u.ravel(),v.ravel()],[.5,-.05],[.5,1.05]])
        faces=mesh.grid(m,n+1)[:,::-1]
        j=np.arange(n);k=(m-1)*(n+1)+j
        if plate:
            # Split the ends of wide folded plates into short quads: a pole
            # fan would cut through the grain where the edge is not planar.
            points=points[:-2];uv=uv[:-2]
            # Leave a narrow strip at either end for the caps themselves.
            chart=uv.reshape(m,n+1,2)
            chart[0,n//2:,1]-=.028
            chart[-1,n//2:,1]+=.028
            j=np.arange(n//2-1)
            cap=np.vstack((np.c_[j+1,j,n-j-1],np.c_[j+1,n-j-1,n-j-2]))
            faces=np.vstack((faces,cap,cap[:,::-1]+(m-1)*(n+1)))
        else:
            faces=np.vstack([faces,np.c_[j+1,j,j*0+len(points)-2],np.c_[k,k+1,j*0+len(points)-1]])
        a,b,c=points[faces].transpose(1,0,2)
        if (np.cross(b-a,c-a)*a).sum()<0: faces=faces[:,::-1]
        if callable(paint): rgb=paint(*points.T,*uv.T)
        else:rgb=np.broadcast_to(paint,points.shape)
        rgb=np.clip(rgb/255.,0.,1.)**2.2
        tint=np.c_[rgb,np.full(len(rgb),rough)]
        rig=np.broadcast_to(self.rig[::-1],uv.shape)
        self.parts.append((points,faces,uv*repeat+self.rng.uniform(0,1,2),rig,tint))

    def tube(self,path,r,paint,n=10,flat=1.,rough=.49,repeat=(1.,1.)):
        path=np.array(path,float);u,v=frame(path)
        a=np.arange(n)*2*pi/n
        p=path[:,None,:]+np.asarray(r)[:,None,None]*(u[:,None,:]*cos(a)[:,None]+flat*v[:,None,:]*sin(a)[:,None])
        self.loft(p,paint,rough,repeat)

    def bead(self,o,r,paint,n=9,m=5,rough=.49):
        lat=np.linspace(-1.38,1.38,m)[:,None];a=np.arange(n)*2*pi/n
        p=np.stack(np.broadcast_arrays(cos(lat)*cos(a),cos(lat)*sin(a),sin(lat)),-1)
        self.loft(o+p*r,paint,rough)

    def write(self,lib,name):
        data=list(zip(*self.parts))
        p,uv,rig,color=[np.vstack(data[j]) for j in (0,2,3,4)]
        bases=np.cumsum([0]+[len(q) for q in data[0][:-1]])
        t=np.vstack([tri+base for tri,base in zip(data[1],bases)])
        p=(p*.001).astype('f')
        # Seam pairs share normals, not tangents. Use unit face contributions
        # so the tiny cap triangles turn the highlights around the edges.
        q,index=np.unique(p,axis=0,return_inverse=True);index=index.reshape(-1)
        a,b,c=p[t].transpose(1,0,2)
        normal=mesh.unit(mesh.accum(len(q),index[t],mesh.unit(np.cross(b-a,c-a))))[index]
        lib.add(name,'M_SandRunner',p,t,uv=uv,uv1=rig,c=color,n=normal)
