"""One smooth, watertight hanging hand, built at physical scale.

The sleeve, forearm and digits use the same local axes as the rig. The
surface runs continuously over the thumb pad, wrist and web spaces. All
station, radius and detail measurements here are in mm. Only the emitted
positions, in metres, leave this module.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
from mesh import grid


def smooth(x):
    s=np.clip(x,0.,1.)
    return s*s*(3.-2.*s)


def union(a,b,k):
    h=np.maximum(0.,k-np.abs(a-b))/k
    return np.minimum(a,b)-.25*k*h*h


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)


def segment(start,end,r0,r1,pts):
    x,y,z=pts;dx,dy,dz=end-start
    u=x-start[0];v=y-start[1];w=z-start[2]
    t=np.clip((u*dx+v*dy+w*dz)/(dx*dx+dy*dy+dz*dz),0.,1.)
    return np.sqrt((u-t*dx)**2+(v-t*dy)**2+(w-t*dz)**2)-r0-t*(r1-r0)


# Gardens of capillaries are finer than an on-screen pixel, but the cool
# dorsal vessels and warmer flexure folds are still visible at arm's length.
# Metacarpal, proximal joint, middle joint, distal pad (not tip).
RAYS=(
    ((145,1,-602,11.6),(158.7,-1,-639,9.54),(167,-12,-663,7.96),(171,-25,-678,7.77)),
    ((124,2,-605,12.4),(134.5,-1.7,-645,10.24),(143,-15,-672,8.78),(147,-31,-687,8.02)),
    ((105,.1,-604,11.5),(111.4,-5.7,-641,9.22),(118.25,-19,-664,8.21),(122,-37,-679,7.52)),
    ((86,-1,-600,10.3),(90,-8,-631,8.72),(94,-21,-651,7.33),(96,-38,-664,6.74)),
    ((103,-3,-555,18.3),(132,-9,-576,16.9),(156,-17,-596,12.75),(173,-21,-616,10.41))
)
# Z, centre, radii. Convex heel, flattened dorsum, deeper thenar muscle,
# a slim neck just ahead of the wrist bones. The proximal end hides in cloth.
WRIST=np.array([(-640,122,-4,1,1),(-634,121,-2,28,8.7),(-626,117,-2,39,12.8),
    (-616,115,-1,42.4,16.4),(-605,112,-1,44.0,18.3),(-586,106,-3,41.4,21.2),
    (-567,96,-2,36.1,21.3),(-546,83,0,31.35,21.7),(-533,74,0,30.7,22.3),
    (-520,67,0,30.1,23.2),(-503,58,0,31.2,24.5),(-475,45,0,34.,27.1),
    (-453,34,0,35.8,29.3),(-429,23,0,36.2,31.),(-415,18,0,31,26),
    (-405,14,0,20,16),(-397,10,0,1,1)],float)


def carve(add):
    # The sampling pitch bounds both the geometry budget and open gaps
    # between relaxed fingers. Sample distinct grids on X, Y and Z.
    pitch=1.93
    origin=np.array([-28.5,-59.2,-707.4]);bounds=np.array([197.,45.,-388.])
    axes=[np.arange(lo,hi,pitch,dtype='f')for lo,hi in zip(origin,bounds)]
    x,y,z=np.meshgrid(*axes,indexing='ij',sparse=True)
    pose=PchipInterpolator(WRIST[:,0],WRIST[:,1:],axis=0)
    cx,cy,rw,rh=np.moveaxis(pose(z.clip(*WRIST[[0,-1],0])).astype('f'),-1,0)
    dx=(x-cx)/rw;dy=(y-cy)/rh
    # Round off the radial and ulnar extremes. The back is flatter than the palm.
    g=np.sqrt(dx*dx+dy*dy);power=smooth((-z-534.)/59.)*.22
    fld=(g-1.-power*(1.-np.minimum(1.,dx**4+dy**4)))*rh
    fld=np.maximum(fld,np.maximum(-639.-z,z+398.))
    def bulge(c,r,fall=6.):
        nonlocal fld
        other=(np.sqrt(((x-c[0])/r[0])**2+((y-c[1])/r[1])**2+((z-c[2])/r[2])**2)-1.)*min(r)
        fld=union(fld,other,fall)
    bulge((92.,-11.,-584.),(25.,15.,32.),9.)
    bulge((118.,-12.,-572.),(17.6,15.2,31.),12.7)
    bulge((57.5,9.,-533.),(11.,13.4,12.),6.)
    bulge((99.,4.,-546.),(13.,14.1,18.5),6.)
    # Tendon ridges with paired knuckle peaks. They narrow down the wrist
    # rather than making four parallel creases along the entire hand.
    stretch=np.exp(-((z+582.)/47.)**2)
    across=np.clip((-z-523.)*.0115,0.,1.)
    for i,peak in enumerate((-.70,-.239,.228,.674)):
        centre=peak*(.54+.46*across)+.058*np.sin(.043*z+1.26*i)
        q=np.exp(-((dx-centre)/.112)**2)*smooth((dy-.23)/.41)
        fld-=q*(1.55*stretch+1.41*np.exp(-((z+610.+2.7*np.sin(i*1.6))/10.8)**2))
    def chain(ray):
        line=np.array(ray,dtype='f');d=None
        for a,b in zip(line,line[1:]):
            value=segment(a[:3],b[:3],a[3],b[3],(x,y,z))
            d=value if d is None else union(d,value,2.1)
        return d
    # The blend radius closes a real web at each root. Farther down the
    # fingers it contracts, so the four fingertips stay disconnected.
    for i,ray in enumerate(RAYS):
        w=1.98+10.1*smooth((z+645.)/27.) if i<4 else 3.8+17.6*smooth((z+616.)/48.)
        fld=union(fld,chain(ray),w)
    # Bed of the thumb, not the free joint. Avoid a hard cylindrical pierce.
    bulge((127.,-8.,-575.),(19.,15.,23.),10.)
    p,faces,_,_=marching_cubes(fld,0.,spacing=(pitch,)*3,allow_degenerate=False,gradient_direction='ascent')
    v=p.astype(float)+origin
    faces=faces.astype(np.int32)
    # Surface-net fairing, zero average shrink per pair of steps. Prevents
    # a diagonal facet at the web while retaining joint contours.
    edges=np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);N=len(v)
    adjacency=coo_matrix((np.ones(len(edges)),edges.T),shape=(N,N)).tocsr()
    count=adjacency.sum(axis=1).A
    for step in (.56,-.49,.51,-.47,.37):v+=step*(adjacency@v/count-v)
    def orient(a,b,c):return np.einsum('ij,ij->',a,np.cross(b,c))
    if orient(*v[faces].transpose(1,0,2))<0.:faces=faces[:,[0,2,1]]
    x,y,z=v.T
    x0,y0,rx,ry=pose(z).T
    # Skin creases wrap only part of a joint. Multiple variation scales are
    # attached to the anatomy; no view-, time- or light-dependent noise.
    colour=np.tile([.313,.156,.096],(len(v),1))
    warmer=np.zeros(len(v));furrow=np.zeros_like(warmer)
    normal=np.zeros_like(v);a,b,c=v[faces].transpose(1,0,2);tri=np.cross(b-a,c-a)
    for k in range(3):np.add.at(normal,faces[:,k],tri)
    normal=unit(normal);back=smooth((normal[:,1]+.31)*1.12)
    for i,ray in enumerate(RAYS):
        line=np.array(ray,float)
        for k,r in enumerate(line):
            vec=v-r[:3];r2=np.einsum('ij,ij->i',vec,vec)
            if k==0:
                warmer+=.34*np.exp(-r2/406.)*back
            elif k==3:
                warmer+=.77*np.exp(-r2/180.)
            else:
                axis=unit(line[k+1,:3]-line[k-1,:3]);d=vec@axis
                w=np.exp(-r2/(r[3]*1.36)**2)
                fold=d-.54*np.sin(.26*x+i)-.19*(vec[:,0]+.23*vec[:,1])
                f=np.exp(-((fold+1.63)/.94)**2)+.62*np.exp(-((fold-1.6)/1.07)**2)
                furrow+=w*f;warmer+=.66*w
    dorsal=back*np.exp(-((z+560.)/68.)**2)
    crease=z+520.+.097*(x-x0)+1.4*np.sin(.134*y)
    furrow+=.63*np.exp(-(crease/1.53)**2)+.45*np.exp(-((crease-5.3)/1.38)**2)
    vein=dorsal*(np.exp(-((x-x0+8.+4.8*np.sin(.069*z)+1.31*np.sin(.18*z))/2.07)**2)+
                 .72*np.exp(-((x-x0-10.+.17*(z+574.)+3.75*np.cos(.075*z))/1.76)**2))
    relief=np.clip(.54*vein-.45*furrow,-.48,.55)
    v+=normal*relief[:,None]
    # Warm joints, salt-lightened palm, colder narrow veins and cloudy
    # tan variation: keep contrast low enough to survive a hard setting sun.
    pink=np.minimum(1.,warmer+.48*furrow)
    colour+=pink[:,None]*[.107,.018,.012]-vein[:,None]*[.064,.002,.001]
    colour+=(1.-back[:,None])*smooth((-z[:,None]-512.)/46.)*[.067,.049,.043]
    mottling=.039*np.sin(x*.372+y*.173)*np.sin(z*.278+x*.091)+.032*np.cos(z*.105-y*.175)*np.sin(.19*x+.036*z)+.039*np.cos(.086*z-.105*x)
    colour*=(1.+mottling-.182*furrow-.17*smooth((z+453.)/29.))[:,None]
    roughness=.513+.056*back-.088*pink+.019*mottling-.021*vein
    uv=np.stack((x-.227*z+.447*y,z+.413*y-.062*x),-1)/92.
    add(v*.001,faces,uv,5,colour,roughness)
    # Nail plates follow the distal segment. Intersect the actual marched
    # surface along the local outward normal. Edges sink into the cuticle.
    for i,ray in enumerate(RAYS):
        line=np.array(ray,float);start,end=line[-2:,:3];ax=unit(end-start)
        outside=np.array([0.,1.,0.]) if i<4 else np.array([.76,.63,.03])
        across=unit(np.cross(ax,outside));dorsal=np.cross(across,ax)
        centre=end-ax*2.35
        local=np.stack((across,ax,dorsal));b=(v-centre)@local.T
        sel=(np.abs(b[:,0])<14.)&(np.abs(b[:,1])<16.)&(b[:,2]>0)&(b[:,2]<15.)&((normal@dorsal)>.15)
        from scipy.interpolate import LinearNDInterpolator
        interp=LinearNDInterpolator(b[sel,:2],b[sel,2])
        a,r=np.meshgrid(np.linspace(-np.pi,np.pi,25),np.linspace(.025,1.,9))
        su=np.sign(np.cos(a))*np.abs(np.cos(a))**.713*r;sv=np.sign(np.sin(a))*np.abs(np.sin(a))**.758*r
        nx=su*(5.07,5.50,5.06,4.35,6.10)[i];ny=sv*(6.,6.5,6.05,5.13,7.2)[i]
        height=interp(nx,ny);assert np.isfinite(height).all(),('missing nail bed',i)
        plate=centre+nx[...,None]*across+ny[...,None]*ax+(height+.65-.44*r*r)[...,None]*dorsal
        tip=smooth((sv-.676+.12*su**2)/.164);merge=smooth((r-.78)/.22)
        tint=np.array([.495,.258,.191])+tip[...,None]*[.142,.177,.127]-merge[...,None]*[.077,.052,.039]
        add(plate*.001,grid(*a.shape),np.stack((su,sv),-1)*.12,6,tint,.35)
