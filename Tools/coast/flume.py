"""Two-dimensional shallow swash. The finite-volume grid follows actual XYZ
at the centre of the walk. It is not a render, a reflection or a visibility bake.
Length in metres, time in seconds. q = [water thickness, x speed, y speed].
"""
from pathlib import Path
import sys
import numpy as np
import numba as nb
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.spatial.transform import Rotation

G=9.81
DX=.0625
PERIOD=24.
FRAMES=512
STEPS=11
DT=PERIOD/(FRAMES*STEPS)
# The production rectangle extends one to three metres beyond every edge
# of the packed output. Side walls and offshore forcing live in this apron.
X0,Y0=-18.,-8.75
NX,NY=576,208
CROP=(slice(56,184),slice(32,544)) # x=-16..16, y=-5.25..2.75


@nb.njit(inline='always')
def flux(z0,z1,h0,h1,u0,u1,v0,v1):
    """HLL normal flux with hydrostatic bed-step reconstruction, upwind
    tangent momentum. Subtract the static pressures on the two sides *before*
    accumulation. A still pool on a slope must have no residual traction.
    """
    high=max(z0,z1)
    a=max(0.,h0+(z0-high));b=max(0.,h1+(z1-high))
    if max(a,b)<1e-10:return 0.,0.,0.,0.
    l=u0 if a>1e-9 else 0.
    r=u1 if b>1e-9 else 0.
    ca=np.sqrt(G*a);cb=np.sqrt(G*b)
    lo=min(l-ca,r-cb,0.);hi=max(l+ca,r+cb,0.)
    inv=1./max(hi-lo,1.e-10)
    ql=a*l;qr=b*r
    adv=(hi*ql-lo*qr+lo*hi*(b-a))*inv
    pl=.5*G*a*a;pr=.5*G*b*b
    flow=(hi*(ql*l+pl)-lo*(qr*r+pr)+hi*lo*(qr-ql))*inv
    return adv,flow-pl,flow-pr,adv*(v0 if adv>0 else v1)


@nb.njit(cache=False)
def advance(bed,q,dest,dt,dx,ocean,closed):
    ny,nx=bed.shape;s=dt/dx
    # One writer per interface. A dry neighbour can be flooded from either
    # axis, and shared face mass cancels exactly, including at a step.
    for i in range(ny):
        for j in range(nx):
            h=q[0,i,j];dest[0,i,j]=h;dest[1,i,j]=q[1,i,j]*h;dest[2,i,j]=q[2,i,j]*h
    for i in range(ny):
        for j in range(nx):
            h=q[0,i,j];u=q[1,i,j];v=q[2,i,j];z=bed[i,j]
            if j+1<nx:
                m,l,r,t=flux(z,bed[i,j+1],h,q[0,i,j+1],u,q[1,i,j+1],v,q[2,i,j+1])
                dest[0,i,j]-=s*m;dest[0,i,j+1]+=s*m
                dest[1,i,j]-=s*l;dest[1,i,j+1]+=s*r
                dest[2,i,j]-=s*t;dest[2,i,j+1]+=s*t
            if i+1<ny:
                m,l,r,t=flux(z,bed[i+1,j],h,q[0,i+1,j],v,q[2,i+1,j],u,q[1,i+1,j])
                dest[0,i,j]-=s*m;dest[0,i+1,j]+=s*m
                dest[1,i,j]-=s*t;dest[1,i+1,j]+=s*t
                dest[2,i,j]-=s*l;dest[2,i+1,j]+=s*r
            if j==0 or j+1==nx:
                # Slip wall outside the displayed patch.
                sign=-1. if j==0 else 1.
                dest[1,i,j]-=s*h*u*(2.*max(sign*u,0.)+np.sqrt(G*h))
            if i+1==ny or (closed and i==0):
                sign=-1. if i==0 else 1.
                dest[2,i,j]-=s*h*v*(2.*max(sign*v,0.)+np.sqrt(G*h))
            if i==0 and not closed:
                # Impose only the incoming characteristic; backwash may leave
                # through the paddle. No water is injected above the ebbing bed.
                if z<-.05:
                    c=np.sqrt(G/(-z));target=.5*(ocean[2,j]+c*ocean[0,j]+v-c*(z+h))
                    hh=max(0.,(target-v)/c+h);f=target*hh
                    dest[0,i,j]+=s*f;dest[2,i,j]+=s*(f*target+.5*G*(hh*hh-h*h))
                    dest[1,i,j]+=s*f*(ocean[1,j] if f>0 else u)
    for i in range(ny):
        for j in range(nx):
            h=dest[0,i,j]
            if h< -1.e-9:raise ValueError('negative depth, reduce the Courant step')
            if h<.00012:
                dest[0,i,j]=max(h,0.);dest[1,i,j]=0.;dest[2,i,j]=0.
            else:
                u=dest[1,i,j]/h;v=dest[2,i,j]/h
                drag=.014+.052*max(0.,1.-h/.048)
                resistance=1.+dt*drag*np.sqrt(u*u+v*v)/h
                dest[1,i,j]=u/resistance;dest[2,i,j]=v/resistance


def chart(d):
    """Top envelope of the transformed scans in the same grid as the
    triangulated shore. Refuse to re-use an unrelated level or nominal circles.
    """
    import json,cv2
    from tideline import Ground
    d=Path(d);poses=json.loads((d/'placement.json').read_text())['stands']
    x=X0+(np.arange(NX)+.5)*DX;y=Y0+(np.arange(NY)+.5)*DX
    xx,yy=np.meshgrid(x,y);sand=Ground(d).height(xx,yy);bed=sand.copy();seen=0
    for stand in poses:
        name=stand['mesh']
        if not name.startswith(('SM_Basalt','SM_Reef','SM_Ledge')):continue
        file=d/(name+'.bin');_,n,_,_=np.fromfile(file,'<u4',4)
        vertices=np.memmap(file,'<f4',mode='r',offset=16,shape=(int(n),18))[:,:3]
        for px,py,pz,yaw,pitch,roll,sx,sy,sz in stand['poses']:
            if abs(px)>4000 or py>1800 or py<-2600:continue
            v=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(vertices*[sx,sy,sz])
            v+=np.array([px,py,pz])*.01
            j=np.floor((v[:,0]-X0)/DX).astype(int);i=np.floor((v[:,1]-Y0)/DX).astype(int)
            keep=(i>=0)&(i<NY)&(j>=0)&(j<NX)
            if not keep.any():continue
            np.maximum.at(bed,(i[keep],j[keep]),v[keep,2]);seen+=1
    assert seen>=4 and np.sum(bed-sand>.12)>800
    # Fill pinholes in the point envelope, never a real channel between boulders.
    bed=np.maximum(sand,cv2.morphologyEx(bed,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3))))
    bed=gaussian_filter(bed,.49,mode='nearest')
    # Absorbing paddles and mirrors are outside the crop; taper the rocks only
    # in the small offshore relaxation zone. No wall at the open boundary.
    blend=np.clip((yy-Y0-.34)/1.21,0.,1.)
    bed=sand+np.maximum(0.,bed-sand)*blend
    return x,y,sand,np.ascontiguousarray(bed)


def boundary(x,bed,section,scale=1.):
    """Use the already calibrated incident wave set. Two smaller off-axis
    sets break up the continuous wall at a cost that is paid only once."""
    from scipy.ndimage import map_coordinates
    from terrain import coast
    t=np.arange(FRAMES*STEPS,dtype=float)[:,None]*DT
    path=.82*(Y0+.5*DX-coast(x))+.287
    # The slightly shorter cross-section reaches the berm earlier than the
    # unscaled terrain. Lead the offshore paddle by the travel time difference.
    lag=.58-.083*x+.245*np.sin(.39*x)+.083*np.sin(1.19*x)
    f=(t+lag[None,:])*2.*np.pi/PERIOD
    loc=np.array(np.broadcast_arrays(f*(1024./(2.*np.pi)),(path+10.)*(1024./12.)-.5))
    displaced=map_coordinates(section['surface'],loc,order=1,mode='grid-wrap')
    speed=map_coordinates(section['speed'],loc,order=1,mode='grid-wrap')
    qx=x[None,:];g=2.*np.pi*t/PERIOD
    cross=.0115*np.sin(13*g-.48*qx+.73)+.0075*np.sin(18*g+1.11*qx-1.6)
    cross+=.006*np.sin(24*g-.84*qx+2.35)+.0038*np.sin(29*g+1.8*qx)
    local=.126*np.sin(.298*qx-3*g)+.14*np.sin(.734*qx+2*g+.6)
    mod=scale*(1.076+local)
    drive=np.zeros((len(t),3,len(x)))
    drive[:,0]=-.031+mod*displaced+cross
    drive[:,1]=.158*speed+.017*np.sin(13*g-.48*qx+.73)-.013*np.sin(18*g+1.11*qx-1.6)
    drive[:,2]=mod*speed+np.sqrt(G/np.maximum(.15,-bed[0]))*cross
    return drive


def integrate(bed,drive,cycles):
    """Solve all fluxes, not a velocity noise approximation. Save cell states
    only for two adjacent cycles: tail of spin-up and measured production loop."""
    q=np.zeros((3,)+bed.shape);q[0]=np.maximum(-bed-.031,0.);work=np.empty_like(q)
    cache=np.zeros((FRAMES,3,128,512),dtype='f');prior=cache[:32].copy()
    assert cycles>=2 and len(drive)==FRAMES*STEPS
    for k in range(cycles):
        cfl=0.;peak=0.
        for i in range(len(drive)):
            if i%STEPS==0:
                j=i//STEPS
                if k==cycles-1:cache[j]=q[:,CROP[0],CROP[1]]
                elif k==cycles-2 and j<32:prior[j]=q[:,CROP[0],CROP[1]]
                if j%32==0:
                    assert np.isfinite(q).all()
                    sigma=(np.abs(q[1])+np.abs(q[2])+2.*np.sqrt(G*q[0]))*DT/DX
                    cfl=max(cfl,float(sigma.max()));peak=max(peak,float(np.max(q[0]+bed)))
            target=drive[i]
            if k==0 and i*DT<6.:
                a=.5-.5*np.cos(np.pi*(i*DT/6.))
                target=target*a;target[0]+=(1.-a)*(-.031)
            advance(bed,q,work,DT,DX,target,False);q,work=work,q
        print('Flow cycle',k+1,'peak directional CFL',round(cfl,4),'max depth',round(float(q[0].max()),4),flush=True)
        assert cfl<.92
    # Line up the first and final incoming states. Even after spin-up, minor
    # residual circulations travelling along a rock can outlast the 24s cycle.
    # Use the real next period to join at identical phases, not a fade to rest.
    extended=np.empty_like(prior)
    for i in range(len(extended)*STEPS):
        if i%STEPS==0:extended[i//STEPS]=q[:,CROP[0],CROP[1]]
        advance(bed,q,work,DT,DX,drive[i],False);q,work=work,q
    drift=np.mean(abs(extended[:,0]-cache[:32,0]));old=np.mean(abs(prior[:,0]-cache[:32,0]))
    print('Adjacent cycles, thickness difference mean (m)',round(float(old),6),round(float(drift),6),flush=True)
    for j in range(len(extended)):
        a=.5+.5*np.cos(np.pi*j/(len(extended)-1))
        cache[j]=extended[j]*a+cache[j]*(1.-a)
    return cache,drift,cfl


def signals(states,bed,sand):
    """Free surface with dry-side continuation under exposed sand, signed
    velocity, and a transported, finite-lived air fraction. No light or colour."""
    import cv2
    from terrain import smooth
    cv2.setNumThreads(2)
    nt,_,height,width=states.shape;dt=PERIOD/FRAMES
    heights=np.empty((nt,height,width),'f');production=np.empty_like(heights)
    vel=states[:,1:];thickness=states[:,0]
    obstruction=(bed-sand>.025).astype('f')
    rock=gaussian_filter(obstruction,1.48)
    gy,gx=np.gradient(rock,DX)
    for k in range(nt):
        h=thickness[k];u,v=vel[k]
        # Do not let the scalar take the elevation of the top of a dry
        # boulder. Continue the nearest wetted face through the solid instead.
        wet=h>.0013;hit=distance_transform_edt(~wet,return_distances=False,return_indices=True)
        eta=(h+bed)[tuple(hit)];eta=np.where(wet|(obstruction>.5),eta,np.minimum(eta,sand-.004))
        heights[k]=cv2.GaussianBlur(eta,(5,5),.64)
        dx=np.gradient(heights[k],DX,axis=1);dy=np.gradient(heights[k],DX,axis=0)
        comp=-(np.gradient(u,DX,axis=1)+np.gradient(v,DX,axis=0))
        jump=np.sqrt(dx*dx+dy*dy);speed=np.sqrt(u*u+v*v)
        # Local deceleration, steepening and flow into a windward face trap
        # air. Faster jets shed bubbles into the lee rather than a fixed halo.
        hitwall=np.maximum(0.,u*gx+v*gy)
        shore=1.-smooth(.18,.37,h)
        overturn=np.maximum(0.,(jump-.057)*12.+.63*np.maximum(0.,comp-.61))
        bore=np.clip(overturn,0.,6.)*(.24+.76*smooth(.018,.73,speed+.24*jump))
        impact=np.clip(1.75*hitwall+3.1*rock*np.maximum(0.,speed-.152),0.,7.)
        production[k]=(bore*shore+impact)*smooth(.0008,.009,h)
    foam=np.zeros_like(heights);state=np.zeros((height,width),'f');iy,ix=np.indices(state.shape,dtype='f')
    # Two passes through the saved velocity field initialise the decay memory
    # over the wrap. Transport is evaluated upstream in both horizontal axes.
    for k in range(-96,nt):
        h=thickness[k];u,v=vel[k];a=ix-u*(dt/DX);b=iy-v*(dt/DX)
        last=cv2.remap(state,a,b,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        last=cv2.GaussianBlur(last,(3,3),.40)
        state=1.-(1.-last*np.exp(-dt*1.52))*np.exp(-dt*production[k]*2.05)
        state*=np.clip(h/.0027,0.,1.);state=state.astype('f')
        if k>=0:foam[k]=state
    foam=gaussian_filter(foam,(.56,.63,.63),mode=('wrap','nearest','nearest'))
    return heights,vel,foam


def export(src,out,cycles=3,scale=1.):
    from PIL import Image
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    x,y,sand,bed=chart(src)
    with np.load(Path(src)/'swash-profile.npz') as section:drive=boundary(x,bed,section,scale)
    print('Incident chart',bed.shape,'rock cells',np.sum(bed-sand>.07),'paddle p01/99',np.round(np.percentile(drive[:,0],[1,99]),4),flush=True)
    q,drift,cfl=integrate(bed,drive,cycles)
    base,hard=sand[CROP].astype('f'),bed[CROP].astype('f')
    level,velocity,foam=signals(q,hard,base)
    inside=q[:,0]>.002
    print('Wet height (m), speed (m/s), foam fraction',np.round(np.percentile(level[inside],[.1,50,99.9]),4),np.round(np.percentile(np.abs(velocity[:,1][inside]),[50,99,100]),4),np.mean(foam>.137),flush=True)
    target=np.empty((FRAMES,128,512,4),'u1')
    for i,a in enumerate((.5+level/.5,.5+velocity[:,0]/4.,.5+velocity[:,1]/4.,foam)):
        target[:,:,:,i]=np.uint8(np.clip(a*255+.5,0,255))
    atlas=target.reshape(32,16,128,512,4).transpose(0,2,1,3,4).reshape(4096,8192,4)
    Image.fromarray(atlas).save(out/'T_Channels.png',compress_level=2)
    np.savez(out/'channel-profile.npz',x=x[CROP[1]],y=y[CROP[0]],ground=base,bed=hard,period=PERIOD,cfl=cfl,drift=drift,drive=drive[::STEPS])


if __name__=='__main__':
    src=Path(sys.argv[1]);export(src,Path(sys.argv[2]) if len(sys.argv)>2 else src,*([int(sys.argv[3])]if len(sys.argv)>3 else []),scale=float(sys.argv[4]) if len(sys.argv)>4 else 1.)
