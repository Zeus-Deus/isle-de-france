"""Optical source textures. Generate once; light and view are still resolved by Unreal."""
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter
from PIL import Image


def png(path,a):
    Image.fromarray(np.uint8(np.clip(a*255+.5,0,255))).save(path,compress_level=2)


def field(N,sig,rng,aspect=1):
    a=gaussian_filter(rng.normal(size=(N,N)).astype('f'),(sig,sig*aspect),mode='wrap',truncate=3)
    return (a-a.mean())/a.std()


def ocean(write):
    N=1024; rng=np.random.default_rng(1285)
    # Periodic, wind-aligned normal lobes at four scales; sample at independent velocities.
    a=field(N,5,rng,2.7)+2.5*field(N,13,rng,2.7)+4.8*field(N,28,rng,3.8)+.31*field(N,2,rng,1.65)
    a+=field(N,9,rng,1.1)*.52
    dy,dx=[(np.roll(a,-1,i)-np.roll(a,1,i))*.5 for i in [0,1]]
    curl=field(N,2,rng)+1.4*field(N,6,rng)+1.1*field(N,22,rng)
    tex=np.dstack((.5+dx*.53,.5+dy*.53,.5+curl*.088,.5+field(N,38,rng)*.18))
    write('T_Chop','data',tex)
    # Keep the original deterministic foam sequence. The former three
    # decorative patterns are superseded by depth-resolved light from
    # capillary.build_bank. Advance only their nine RNG draws, no splats.
    for _ in range(9):rng.normal(size=(N,N))
    # Foam is a packed field of torn films and cell rims. Morph the threshold at runtime.
    b=field(N,3,rng)+field(N,9,rng)*1.3+field(N,27,rng)*1.4+field(N,50,rng)*.9
    holes=np.zeros((N,N),'f');rings=holes.copy()
    for f in [17,6,2.5]:
        m=rng.uniform(size=(N,N))<.19/f**2
        dist=cv2.distanceTransform(np.tile(np.uint8(~m),(3,3)),cv2.DIST_L2,5)[N:2*N,N:2*N]
        sz=f*(.7+field(N,f,rng)*.15)
        holes=np.maximum(holes,np.clip((sz-dist)*1.7+.3,0,1))
        rings=np.maximum(rings,np.exp(-((dist-sz)/1.07)**2))
    write('T_Froth','data',np.dstack((.5+.107*b,holes,rings,.5+.19*field(N,1.5,rng))))


def dome(source,write):
    # Match the cloud field to a brighter, clear-sun environment and suppress the donor
    # disks; the live photometric sun has a separately resolved disk in M_Sky.
    clouds=cv2.imread(str(source/'kloppenheim_06_puresky/hdri.hdr'),-1)
    clear=cv2.imread(str(source/'qwantani_late_afternoon_puresky/hdri.hdr'),-1)
    w=8192;h=2048
    # Sky occupies only upper hemisphere. Remap the source sun height about the horizon.
    y,x=np.mgrid[:h,:w].astype(np.float32);u=x/w;v=1-y/h
    def sample(im,sunx,stretch):
        hh,ww=im.shape[:2]; sy=(1-v/(stretch+(1-stretch)*v))*hh*.5
        return cv2.remap(im,(u+sunx-.5)*ww,sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    cloud=sample(clouds,.61,1.03)/.58
    sky=sample(clear,.6,.54)/.28
    sep=np.hypot((u-.5)*360,v*90-11.4)
    blend=(.49+.37*np.clip((sep-7)/56,0,1))*(.15+.85*np.clip((sep-2)/18,0,1))
    # Measured broad glow without saturated radiance over the entire skylight capture.
    sky=np.minimum(sky,5+np.exp(-sep*.12)[:,:,None]*5.5)
    cloud=np.minimum(cloud,8.0)
    im=sky+(cloud-sky)*blend[:,:,None]
    im*=np.array([1.13,1.04,.98],dtype=np.float32)
    # Suppress the low, grey aerosol veil in the side-light quadrants.
    # Estimate molecular sky from the clear exposure and keep the neutral
    # cloud cores and their silver edges. Do not recolour sand or the sun.
    # BGR before output; the light-function footprint straddles the western
    # azimuth. Leave that sector, the horizon and the zenith continuous.
    def rise(a,b,t):
        t=np.clip((t-a)/(b-a),0.,1.);return t*t*(3.-2.*t)
    side=rise(24.,56.,np.abs(360.*(u-.5))) * (1.-rise(119.,165.,np.abs(360.*(u-.5))))
    height=rise(.017,.132,v)*(1.-rise(.27,.65,v))
    neutral=rise(.505,.79,im[:,:,2]/np.maximum(.02,im[:,:,0]))
    window=(side*height)[:,:,None]
    molecular=sky*np.array([1.58,1.023,.565],dtype='f')
    clean=im*np.array([1.33,1.016,.709],dtype='f')
    # The clear radiance fills the grey spaces between clouds. Keep bright
    # edges optically thick, and a substantial part of their blue-grey base.
    clear=clean+.39*(molecular-clean)
    bank=np.minimum(im*1.29,im+.81)
    coverage=neutral*rise(.74,1.92,im[:,:,1])
    im+=window*(clear+(bank-clear)*coverage[:,:,None]-im)
    # Trim the grey lower shelf on the upwind sides. Use the clear sky
    # exposure in the gaps; keep the observed cloud edges and let the sun's
    # actual light-function rays use the unmodified western field. The new
    # radiance is also what the moving specular/indirect capture receives.
    opening=(side*rise(.012,.087,v)*(1.-rise(.27,.53,v)))[:,:,None]
    silver=rise(1.61,3.43,im[:,:,1])[:,:,None]
    exposed=im*np.float32([1.151,1.111,.836])
    scattered=im*np.float32([1.047,1.103,1.196])
    exposed+=(scattered-exposed)*silver
    im+=(exposed-im)*opening
    im+=np.exp(-sep*.195)[:,:,None]*np.array([.34,.66,1.4],np.float32)
    write('T_Sky','hdr',im[:,:,::-1])


def carbonate(rgb,normal):
    # Separate scan frequencies in texture space. The long ridges on the
    # donor beach face a single wind direction; our berm already models
    # those with world geometry. Keep the angular grains and broken shells.
    # Wrap the convolution margin as this texture must remain periodic.
    def blur(a,sigma):
        border=int(np.ceil(4*sigma));ext=cv2.copyMakeBorder(a,border,border,border,border,cv2.BORDER_WRAP)
        return cv2.GaussianBlur(ext,(0,0),sigma)[border:-border,border:-border].copy()
    mean=np.asarray([.89,.813,.697],'f');chalk=np.asarray([.858,.817,.764],'f')
    rgb=chalk+1.85*(rgb-blur(rgb,3.8))+.98*(rgb-mean)
    # Preserve the measured grain gradients, including the green-channel
    # orientation of the DirectX source. Renormalise before BC5 encoding.
    n=normal[:,:,:2].astype('f')/127.5-1.
    slope=1.36*(n-blur(n,3.95))+.084*n
    l=np.sqrt(1.+np.square(slope).sum(axis=2))
    n=np.dstack((slope,np.ones_like(l)))/l[:,:,None]
    return rgb,np.uint8(np.clip((n+1.)*127.5+.5,0,255))


def substrate(source,write):
    for env,kind,label in [('Ground092A','Color','Sand'),('damp_beach_sand_02','Diffuse','Damp'),('coast_sand_03','Diffuse','Coral'),('coral_gravel','Diffuse','Rubble')]:
        p=source/env;ac=env.startswith('Ground')
        rgb=np.asarray(Image.open(p/(kind+'.jpg')).convert('RGB')).astype('f')/255.
        normal=np.asarray(Image.open(p/('NormalDX.jpg' if ac else 'nor_dx.jpg')).convert('RGB'))
        if label=='Sand':
            rgb,normal=carbonate(rgb,normal)
        if label=='Coral':rgb=rgb*np.array([1.08,1.1,1.13],'f')+.128
        if label=='Damp':rgb=(rgb-np.array([.361,.333,.271],'f'))*1.22+np.array([.63,.559,.469],'f')
        if label=='Rubble':rgb=rgb*.84+.035
        write('T_'+label,'color',rgb)
        write('T_'+label+'N','normal',normal.astype('f')/255.)
    rng=np.random.default_rng(725)
    n=1024
    write('T_Patch','data',np.dstack([.5+.17*field(n,s,rng,a) for s,a in [(35,1.45),(12,2.3),(3,1.1),(.48,1)]]))


def build(d,source):
    d=Path(d);d.mkdir(exist_ok=True,parents=True)
    def write(name,mode,a):
        file=d/(name+('.hdr' if mode=='hdr' else '.png'))
        print(name,a.shape,mode,flush=True)
        if mode=='hdr': assert cv2.imwrite(str(file),a[:,:,::-1].astype('f'))
        else: png(file,a)
    cv2.setNumThreads(3)
    substrate(source,write);ocean(write);dome(source,write)

if __name__=='__main__':
    import sys
    build(Path(sys.argv[1])/'compiled',Path(sys.argv[1])/'source')
