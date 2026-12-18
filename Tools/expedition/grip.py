"""A power grip on weather-stiffened card. Digits follow its actual thickness.
All sculpting in mm; X points out to sea, Y across the page, Z up. Skin and
nail tags preserve the same fabric/skin response as the hanging arms.
"""
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.interpolate import CubicSpline,LinearNDInterpolator
from skimage.measure import marching_cubes
from assets import mesh
from hand import union,smooth,unit,segment
from hardware import Kit

# Index to little finger and an opposed thumb with tip on the facing page.
PADS=[[(172,0),(156,18),(129,27),(104,24)],[(165,-19),(138,-2),(109,5),(85,4)],
      [(156,-36),(127,-24),(102,-20),(81,-22)],[(151,-53),(132,-47),(111,-46),(94,-48)]]

def grip(lib):
    origin=np.array([-80.,53.,-293.]);end=np.array([60.,263.,56.]);pitch=1.35
    x,y,z=np.ogrid[tuple(slice(float(a),float(b),pitch) for a,b in zip(origin,end))];x=x.astype('f');y=y.astype('f');z=z.astype('f')
    field=np.full((x.size,y.size,z.size),1.e4,dtype='f')
    rays=[]
    def chain(ray,k):
        nonlocal field
        flow=np.array(ray,dtype='f');d=None
        for a,b in zip(flow,flow[1:]):
            value=segment(a[:3],b[:3],a[3],b[3],(x,y,z));d=value if d is None else union(d,value,2.4)
        field=union(field,d,k)
    def lobe(loc,r,k):
        nonlocal field
        q=np.sqrt(((x-loc[0])/r[0])**2+((y-loc[1])/r[1])**2+((z-loc[2])/r[2])**2)
        field=union(field,(q-1)*min(r),k)
    # Forearm to heel of hand: palm is oblique to the plate rather than
    # simply centred on the thumb. Proximal end buried inside turned cuff.
    chain([(-39,223,-213,32),(-11,202,-152,25),(2,183,-99,23),(11,172,-73,24)],14)
    lobe((14,169,-48),(22,28,52),18)
    lobe((22,169,-16),(18,24,34),13)
    lobe((20,146,-40),(16,28,34),14)
    lobe((6,173,-66),(23,24,35),10)
    for i,coords in enumerate(PADS):
        r=(1.03,1.08,1.0,.90)[i]
        v=[(u,a,b,t*r)for (a,b),t,u in zip(coords,(12,10.8,9.3,8.2),(27.,26.,24.,16.8))]
        rays.append(np.array(v));chain(v,9.8)
    thumb=[(1,182,-76,16.3),(-10.8,170,-60,14.4),(-16,154,-44,12.3),(-13.7,137.5,-34,10.8)]
    chain(thumb,10.7);rays.append(np.array(thumb))
    # Web and base of the palm must not poke through the 8 mm page stack.
    # Use a smooth repulsion around its edge rather than slicing the surface.
    block=np.maximum(np.maximum(np.abs(x-3.)-5.8,y-166.),-z-99.8)
    field=-union(-field,block,2.4)
    xyz,t,_,_=marching_cubes(field,level=0.,spacing=(pitch,)*3,allow_degenerate=False,gradient_direction='ascent')
    p=xyz.astype(float)+origin;t=t.astype(np.int32)
    edges=np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);N=len(p)
    adj=coo_matrix((np.ones(len(edges)),edges.T),shape=(N,N)).tocsr();mass=adj.sum(axis=1).A
    for step in (.56,-.44,.52,-.37,.37):p+=step*(adj@p/mass-p)
    if np.einsum('ij,ij->',p[t[:,0]],np.cross(p[t[:,1]],p[t[:,2]]))<0:t=t[:,[0,2,1]]
    n=mesh.unit(mesh.accum(N,t,np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])))
    x,y,z=p.T;heat=np.zeros(N);lines=np.zeros(N)
    for i,ray in enumerate(rays):
        for j in [1,2]:
            vec=p-ray[j,:3];proj=vec@unit(ray[j+1,:3]-ray[j-1,:3]);d=(vec*vec).sum(1)
            if i==4:proj+=.28*vec[:,0]+.73*np.sin(z*.27)
            win=np.exp(-d/(ray[j,3]*1.48)**2);heat+=win
            lines+=win*(np.exp(-((proj-1.42)/.92)**2)+.55*np.exp(-((proj+1.64)/1.07)**2))
    crease=z+99-.17*(y-182)+.52*np.sin(x*.45)
    lines+=.6*np.exp(-(crease/1.94)**2)+.34*np.exp(-((crease+4.8)/1.62)**2)
    veins=.7*np.exp(-((z+154)/63)**2)*np.exp(-((y-189+(.30*z+41)+2.53*np.sin(.08*z)) / 2.8)**2)
    stain=.031*np.cos(x*.238+y*.17)*np.sin(.072*z+1.28)-.015*np.sin(.95*x-.56*y)*np.sin(z*.96)
    thumb_fold=np.clip((-x-14.)*.12,0,1)*np.exp(-((y-155.)/14.)**2-((z+46.)/17.)**2)
    curl=y-154.-.65*(z+46.)+.37*np.cos(.91*z)
    lines+=.6*thumb_fold*(np.exp(-((curl-.82)/.86)**2)+.72*np.exp(-((curl+2.67)/.56)**2))
    p+=n*(.57*veins-.74*lines)[:,None]
    heat=np.minimum(1.,heat+.45*lines)
    c=([.348,.170,.106]+heat[:,None]*[.073,.017,.007]-veins[:,None]*[.064,.004,.002])*(1.+stain-.18*lines-.18*smooth((-z-199)/17))[:,None]
    v=[p];tri=[t];aux=[np.tile((5.,0.),(N,1))];pig=[np.c_[c,.512-.061*heat+.027*veins]];uv=[np.c_[x-.227*z+.447*y,z+.413*y-.062*x]/92.]
    for i,ray in enumerate(rays):
        tip=ray[-1,:3];axis=unit(tip-ray[-2,:3]);norm=unit(np.array([-1.,-.12,.06]) if i==4 else np.array([1.,0.,.04]))
        u=unit(np.cross(axis,norm));normal=np.cross(u,axis);o=tip-axis*2.7
        local=(p-o)@np.stack([u,axis,normal]).T
        sel=(np.abs(local[:,0])<14)&(np.abs(local[:,1])<17)&(local[:,2]>0)&(local[:,2]<16)&((n@normal)>.12)
        near=LinearNDInterpolator(local[sel,:2],local[sel,2])
        a,r=np.meshgrid(np.linspace(-np.pi,np.pi,29),np.linspace(.025,1.,11))
        sx=np.sign(np.cos(a))*np.abs(np.cos(a))**.685*r;sy=np.sign(np.sin(a))*np.abs(np.sin(a))**.765*r
        nx=sx*(6.78 if i==4 else 4.93);ny=sy*(7.9 if i==4 else 5.86)
        height=near(nx,ny);assert np.isfinite(height).all(),('bad nail',i)
        plate=o+nx[...,None]*u+ny[...,None]*axis+(height+.68-.59*r*r)[...,None]*normal
        moon=smooth((-.61-sy)*5);free=smooth((sy-.64+.13*sx*sx)*5)
        warm=np.array([.505,.271,.217])+(free*.87+.34*moon)[...,None]*[.21,.23,.197]
        warm*=1.-.28*smooth((r-.773)*4.7)[...,None]
        v.append(plate.reshape(-1,3));tri.append(mesh.grid(*sx.shape)+N);N+=r.size
        aux.append(np.tile((6.,0.),(r.size,1)));pig.append(np.c_[warm.reshape(-1,3),np.full(r.size,.335)]);uv.append(np.stack([nx,ny],-1).reshape(-1,2)/35.)
    # Cuff, two raised seams, actual fold above the wrist and an occluded hem.
    stations=np.array([[-371,-144,259,59,53],[-305,-97,245,52,49],[-264,-67,234,50,45],[-241,-52,228,48,42],[-231,-48,226,50,43],[-221,-43,224,45,41],[-212,-39,221,47,42],[-201,-33,219,46,41],[-192,-28,216,44,39],[-188,-27,215,41,36],[-189,-29,215,37,32],[-195,-32,215,32,28],[-203,-35,217,27,24]],float)
    q,phi=np.meshgrid(np.linspace(0,len(stations)-1,97),np.linspace(-np.pi,np.pi,91),indexing='ij')
    z,x,y,rx,ry=np.moveaxis(CubicSpline(np.arange(len(stations)),stations)(q),-1,0)
    fold=(1.3*np.sin(9*phi+q*.35)+1.2*np.cos(5*phi+.17*q)+.48*np.cos(19*phi+q*.65))
    hem=np.exp(-((q-7.8)/.16)**2)+np.exp(-((q-7.2)/.14)**2)
    c=np.stack([x+(rx+fold+hem)*np.cos(phi),y+(ry+fold+hem)*np.sin(phi),z-12*np.cos(phi)+np.sin(3*phi+.63*q)],-1)
    shade=(.98+.083*fold+.32*hem-.42*smooth((q-8.5)/2))
    rgb=shade[...,None]*[.105,.186,.221]
    v.append(c.reshape(-1,3));tri.append(mesh.grid(*q.shape)[:,[0,2,1]]+N)
    aux.append(np.tile((1.,0.),(q.size,1)));pig.append(np.c_[rgb.reshape(-1,3),np.full(q.size,.81)]);uv.append(np.stack([phi*.39,-z*.005],-1).reshape(-1,2))
    lib.add('SM_PacketHand','M_Stride',np.vstack(v)*.001,np.vstack(tri),uv=np.vstack(uv),uv1=np.vstack(aux),c=np.vstack(pig))
