"""A deterministic, fetch-limited capillary/gravity wave tile and its refracted
irradiance. This is wave data and optical transport, not footage or baked scene
lighting. Discrete frequencies give a closed eight-second first cascade. The
runtime combines different scales, orientations, rates and live perturbations.
"""
from pathlib import Path
import sys
import numpy as np
import cv2
from scipy.fft import ifft2
from scipy.ndimage import gaussian_filter

N=240
SIZE=3.
PERIOD=8.
NFRAME=256

def spectrum():
    rng=np.random.default_rng(90755)
    w=np.fft.fftfreq(N)*N*2.*np.pi/SIZE
    x,y=np.meshgrid(w,w);k=np.hypot(x,y);k[0,0]=1.
    # Broad directional spreading and a small returning sea. Filter both
    # extremely long waves (already in the shoaling solver) and the pixel limit.
    wind=(.342*x+.94*y)/k
    l=2.2**2/9.81
    p=np.exp(-1./(k*l)**2-(k*.0107)**2-(4.8/k)**2)*(.09+wind**2)/k**4
    p*=.15+.85*(wind>0.)
    p[0,0]=0.;p[k>162.]=0.
    amp=(rng.normal(size=x.shape)+1j*rng.normal(size=x.shape))*np.sqrt(.5*p)
    amp*=.095*N**2/np.sqrt(np.sum((k*abs(amp))**2)*.5)
    omega=np.sqrt((9.81*k+.000073*k**3)*np.tanh(.63*k))
    ticks=np.rint(omega*PERIOD/(2*np.pi))
    def evaluate(i):
        spectral=amp*np.exp(-2j*np.pi*i*ticks/NFRAME)
        z,sx,sy=ifft2(np.stack((spectral,spectral*(1.j*x),spectral*(1.j*y))),workers=2).real.astype('f')
        return z,sx,sy
    return evaluate


def optics(z,sx,sy,depth=.35,heading=86.,footprint=.385):
    # Forward splat the refracted beams through the actual wave normals onto
    # a plane 35 cm down. Include the elevation of the wavy entry surface,
    # reject local grazing backfaces and integrate finite sun extent.
    # Integrate 16 entry rays per receiver cell. A broad after-the-fact
    # blur rounded off every bright fold; resolve the converging bundle
    # before integrating its finite angular spread and the grain bed.
    sub=4; w=sub*N; guard=2*sub
    side=w+2*guard
    h,u,v=[cv2.resize(np.pad(a,2,mode='wrap'),(side,side),interpolation=cv2.INTER_CUBIC)[guard:-guard,guard:-guard] for a in (z,sx,sy)]
    ang=np.deg2rad(11.4);az=np.deg2rad(heading)
    ax,ay,az=[np.float32(t) for t in (np.cos(az)*np.cos(ang),np.sin(az)*np.cos(ang),-np.sin(ang))]
    eta=np.float32(1./1.333);nz=1/np.sqrt(1+u*u+v*v)
    inc=np.clip((ax*u+ay*v-az)*nz,0,1)
    b=(eta*inc-np.sqrt(1.-eta*eta*(1.-inc*inc)))*nz
    up=-(eta*az+b);dx=(eta*ax-b*u)/up;dy=(eta*ay-b*v)/up
    # Mean horizontal travel is applied in the material for the actual depth.
    ref=np.float32(eta/np.sqrt(1.-eta*eta*(1.-az*az)))
    s=(np.arange(w,dtype='f')+.5)/sub-.5
    X=(dx*(depth+h)-depth*ax*ref)*(N/SIZE)+s[None,:]
    Y=(dy*(depth+h)-depth*ay*ref)*(N/SIZE)+s[:,None]
    i=np.floor(X).astype('i');j=np.floor(Y).astype('i');fx=X-i;fy=Y-j
    # Incident projected area and Schlick transmission. Average irradiance
    # is normalized over the periodic cell; no energy gain from overlapping rays.
    energy=(inc/nz)*(1.-(.02+.98*(1.-inc)**5))
    flat=np.zeros(N*N)
    for t,Xf in enumerate((1.-fx,fx)):
        for k,Yf in enumerate((1.-fy,fy)):
            index=(((j+k)%N)*N+(i+t)%N).ravel()
            flat+=np.bincount(index,(Xf*Yf*energy).ravel(),minlength=N*N)
    # Residual lobe, ~4.8 mm sigma at 35 cm. Bilinear splatting above
    # contributes its own finite footprint in addition to this blur.
    result=gaussian_filter(flat.reshape(N,N),footprint,mode='wrap')
    return result/result.mean()


# The bank is a second family at 1.38 x the spatial frequency. Its own
# spectrum is evaluated in a frame rotated 62 degrees. Project the same
# sun into that coordinate frame rather than turning the sun with the
# ripples. The projected bundle still travels toward world yaw 86.
BANK_SCALE=1.38
BANK_TURN=62.
DEPTHS=(.13,.30,.56,.90)


def bank_planes(z,sx,sy):
    # Dense sampling in receiver space for the bank train. Spatial units
    # here are scaled with the tile; optical slopes are unchanged. Extra
    # spread accounts for the projected solar disc at longer path lengths.
    channels=[]
    for distance in DEPTHS:
        rms=float(np.hypot(.26,.64*distance))
        flux=optics(z,sx,sy,distance*BANK_SCALE,86.+BANK_TURN,rms)
        channels.append(np.sqrt(flux)/3.25)
    rgba=np.stack(channels,axis=-1)
    return np.uint8(np.clip(rgba[:,:,[2,1,0,3]],0.,1.)*255.+.5)


def build_bank(d):
    d=Path(d);d.mkdir(exist_ok=True,parents=True);cv2.setNumThreads(2)
    source=spectrum();tiles=np.empty((4096,4096,4),'u1')
    for i in range(NFRAME):
        frame=bank_planes(*source(i))
        y,x=divmod(i,16)
        tiles[256*y:256*y+256,256*x:256*x+256]=np.pad(frame,((8,8),(8,8),(0,0)),mode='wrap')
        if i%64==0:print('Submerged light bank, phase',i,flush=True)
    assert cv2.imwrite(str(d/'T_Caustic.png'),tiles,[cv2.IMWRITE_PNG_COMPRESSION,2])


def build(d):
    d=Path(d);d.mkdir(exist_ok=True,parents=True);cv2.setNumThreads(2)
    source=spectrum();tiles=np.empty((4096,4096,4),'u1');stats=[]
    for i in range(NFRAME):
        z,sx,sy=source(i);flux=optics(z,sx,sy)
        y,x=divmod(i,16)
        tile=np.stack((.5+z/.1,.5+sy/.76,.5+sx/.76,np.sqrt(flux)/2.9),axis=2)
        tiles[256*y:256*y+256,256*x:256*x+256]=np.pad(np.uint8(np.clip(tile,0.,1.)*255+.5),((8,8),(8,8),(0,0)),mode='wrap')
        stats.append([z.std(),sx.std(),sy.std(),flux.std(),np.mean(tile>=1.)])
    print('RMS height/slope, caustic sigma, highlights at ceiling:',np.round(np.mean(stats,0),6))
    assert np.allclose(source(0),source(NFRAME),atol=1.e-7)
    assert cv2.imwrite(str(d/'T_Blades.png'),tiles,[cv2.IMWRITE_PNG_COMPRESSION,2])

if __name__=='__main__':
    build(sys.argv[1])
    build_bank(sys.argv[1])
