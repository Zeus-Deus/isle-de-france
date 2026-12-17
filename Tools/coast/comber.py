"""One sloping finite-volume water section, sampled by the coastal shader.

This precomputes where waves steepen, break and drain, not a series of images.
At runtime the shader varies the arrival time and extent alongshore, uses the
live bed, sun and footsteps, and transports cell detail in the flow direction.
Units m, s. Hydrostatic interface reconstruction + HLL flux, quadratic drag.
"""
from pathlib import Path
import sys
import numpy as np
import numba as nb
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from PIL import Image

G=9.81
CELLS=1024
CYCLE=24.
DT=CYCLE/(1024*12)
DX=12./CELLS

def section():
    x=-10.+(np.arange(CELLS)+.5)*DX
    return x,.083*x

@nb.njit(cache=False)
def advance(bed,h,u,paddle,velocity,closed=False):
    """One first-order update. Use the higher bed across a face and keep the
    two reconstructed pressures separate to preserve a resting free surface."""
    N=h.size;h2=np.empty_like(h);u2=np.empty_like(h)
    ratio=DT/DX
    if closed:incoming=0.;impulse=0.
    else:
        # Only the incoming characteristic is prescribed. Let the outgoing
        # wash leave the tank; a rigid wave paddle would form a standing wave.
        z=h[0]+bed[0];c=np.sqrt(G/(-bed[0]))
        target=.5*(velocity+c*paddle+u[0]-c*z)
        thick=max(.0,(target-u[0])/c+h[0])
        incoming=target*thick
        impulse=incoming*target+.5*G*(thick*thick-h[0]*h[0])
    for i in range(N):
        j=min(N-1,i+1)
        bottom=max(bed[i],bed[j])
        l=max(0.,bed[i]+h[i]-bottom);r=max(0.,bed[j]+h[j]-bottom)
        vl=u[i] if l>1e-8 else 0.;vr=u[j] if r>1e-8 else 0.
        if j==i:vr=-vl
        cl=np.sqrt(G*l);cr=np.sqrt(G*r)
        a=min(0.,vl-cl,vr-cr);b=max(0.,vl+cl,vr+cr)
        speed=b-a
        if speed<1e-9:mass=0.;mom=0.
        else:
            lm=l*vl;rm=r*vr
            mass=(b*lm-a*rm+a*b*(r-l))/speed
            mom=(b*(lm*vl+.5*G*l*l)-a*(rm*vr+.5*G*r*r)+a*b*(rm-lm))/speed
        if i==N-1:mass=0.
        depth=max(0.,h[i]+ratio*(incoming-mass))
        q=h[i]*u[i]+ratio*(impulse-mom+.5*G*l*l)
        h2[i]=depth
        if depth<.00008:u2[i]=0.
        else:
            v=q/depth
            u2[i]=v/(1.+DT*.018*abs(v)/depth)
        incoming=mass;impulse=mom-.5*G*r*r
    return h2,u2

@nb.njit(cache=False)
def solve(bed,amp,cycles):
    n=len(bed);h=np.maximum(-bed,0.);u=h*0.
    result=np.empty((2,1024,n),np.float32);c=np.sqrt(G/(-bed[0]))
    for k in range(cycles*12288):
        f=k*(2.*np.pi/12288.)
        paddle=amp*(np.sin(6*f+.29)+.31*np.sin(7*f-.67)+.224*np.cos(11*f+.34)+.18*np.sin(5*f-1.6)+.102*np.cos(17*f)+.10*np.cos(23*f-1.))
        paddle*=min(1.,k*DT/10.)
        h,u=advance(bed,h,u,paddle,paddle*c,False)
        if k%12==0:
            frame=(k//12)%1024
            result[0,frame]=h;result[1,frame]=u
    return result


def export(path,amp=.035,cycles=5):
    x,z=section();time=np.arange(1024)*CYCLE/1024
    h,u=solve(z,amp,cycles)
    assert np.isfinite(u).all() and np.isfinite(h).all()
    wet=h>.002
    edge=np.max(np.where(wet,x,-40.),axis=1)
    if np.min(edge)<-3 or np.max(edge)>1.95:raise ValueError(('run-up outside chart',edge.min(),edge.max()))
    # The dry extension remains below the actual terrain. Extrapolate the last
    # wetted surface into sand rather than allowing a second line to emerge.
    eta=np.where(wet,z+h,(edge[:,None]+.007)*.083-.003)
    eta=gaussian_filter(eta,(.61,1.3),mode=('wrap','nearest')).astype('f')
    v=gaussian_filter(u,(.7,1.1),mode=('wrap','nearest'))
    # Project the bore front (rapid deceleration), then advect and dissipate
    # whitewater as a scalar. No fixed white line follows the dry shore.
    grad=-np.gradient(eta,DX,axis=1)
    contraction=-np.gradient(v,DX,axis=1)
    production=np.maximum(0.,np.minimum(4.,(grad-.047)*10.+np.maximum(0.,contraction-.59)*.44))
    production*=np.clip((.38-h)/.155,0.,1.)*np.clip(h/.007,0.,1.)
    idx=np.arange(len(x),dtype=float);state=np.zeros(len(x));out=np.empty_like(h)
    dt=CYCLE/1024
    for k in range(2048):
        j=k%1024
        transport=np.interp(idx-v[j]*dt/DX,idx,state)
        state=1.-(1.-transport*np.exp(-dt*1.61)) * np.exp(-dt*production[j]*2.05)
        state*=np.clip(h[j]/.001,0.,1.)
        out[j]=state
    foam=gaussian_filter(out,(1.7,2.4),mode=('wrap','nearest'))
    # A running wetness memory: wet for every inundation, then dry at two
    # time scales after the last front. This stays periodic across the seam.
    film=np.empty_like(h);state=0.
    for k in range(2048):
        j=k%1024
        state=np.maximum(np.clip(h[j]/.005,0.,1.),state*np.exp(-dt/1.49))
        film[j]=state
    film=gaussian_filter(film,(.82,1.6),mode=('wrap','nearest'))
    rgba=np.stack((.5+eta/.64,.5+v/6.4,foam,film),axis=2)
    path.mkdir(parents=True,exist_ok=True)
    np.savez(path/'swash-profile.npz',x=x,t=time,bed=z,surface=eta,speed=v,foam=foam,film=film)
    Image.fromarray(np.uint8(np.clip(rgba,0.,1.)*255+.5)).save(path/'T_Swash.png',compress_level=2)
    print('Width and maximum wet reach:',np.round([edge.min(),edge.max(),np.ptp(edge)],4))
    print('CFL',np.max((abs(u)+np.sqrt(G*h))*DT/DX),'max |speed|, froth, eta',np.max(abs(v)),np.max(foam),np.max(abs(eta)))
    print('seam distance (surface, speed, foam / film)',np.round(abs(rgba[0]-rgba[-1]).mean(0),5))

if __name__=='__main__':export(Path(sys.argv[1]),*(float(s) for s in sys.argv[2:3]))
