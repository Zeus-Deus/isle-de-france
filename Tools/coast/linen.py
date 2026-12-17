"""Washed linen at body-camera distance, geometry in metres relative to the hip.
Keep the woven texture in cloth coordinates. A folded front edge, double rows
of stitching, shell rims, thread holes and cross stitches share the same drape.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from mesh import grid,encode,unit

# Radius X, radius Y at stations from turned hem to sternum.
CUT=np.array([[-.063,.0,.144,.186],[-.056,.002,.151,.194],[-.049,.003,.151,.195],[-.037,0,.15,.193],
              [.024,.004,.146,.187],[.089,0,.147,.187],[.16,.007,.135,.186],[.258,.003,.128,.177],
              [.315,.012,.123,.173],[.336,0,.079,.122],[.348,0,.001,.001]])
measure=PchipInterpolator(CUT[:,0],CUT[:,1:])
BUTTONS=(-.014,.078,.171,.264)


def drape(z,theta):
    z,t=np.broadcast_arrays(z,theta);center,depth,width=np.moveaxis(measure(z),-1,0)
    front=np.maximum(0.,np.cos(t))**4
    # Entropic vertical folds twist beneath the belt and relax higher up.
    slack=np.sin(5*t-14*z+.42*np.cos(t*7.-4.*z))
    slack+=.56*np.sin(9*t+2.7*np.sin(z*12.+t)+.38*np.sin(7.*t))
    slant=z+.022*np.sin(2*t+8*z)+.018*np.sin(4*t+3*z)
    pull=np.sin(58*slant+1.4*np.sin(6*t))*.55+.32*np.cos(99*slant+8*t)
    pull*=.43+.9*np.exp(-((z-.045)*10.3)**2)
    dist=.18*t;near=np.exp(-(dist/.021)**2)
    deform=(.0046*slack+.0061*pull)*(.97-.56*near)
    # Two short radiating puckers near each button, never concentric rings.
    for i,station in enumerate(BUTTONS):
        dz=z-station;diag=dz+(-.72 if i%2 else .57)*np.abs(dist)-.19*dist
        away=np.exp(-(dist/.103)**2-(dz/.067)**2)
        deform+=away*(.003*np.exp(-(diag/.009)**2)-.0038*np.exp(-((diag-.012)/.010)**2))
        deform-=.0018*np.exp(-(dist/.013)**2-(dz/.012)**2)
    deform+=.00135*np.sin(13*t-4*z)*np.cos(21.*z+2*t)
    hem=.00147*np.exp(-((z+.049)/.0038)**2)-.00064*np.exp(-((z+.044)/.0032)**2)
    deform+=hem
    bend=1.-np.clip((z-.297)/.051,0.,1.);deform*=bend
    height=z+.0037*np.sin(3*t-.5)*bend+.0031*np.sin(8*t+z*13.8)*np.exp(-abs(z+.06)*21)
    return np.stack((center+(depth+deform)*np.cos(t),(width+deform)*np.sin(t),height),axis=-1)


def centre(z):return -.0045+.003*np.sin(19.*z+.38)+.0053*np.sin(8.*z)


def facing(z,s):
    t=(s+centre(z))/.18;xyz=drape(z,t)
    roll=np.exp(-((np.abs(s)-.0124)/.0019)**2)
    end=np.clip((.311-z)/.008,0.,1.)*np.clip((z+.062)/.004,0.,1.)
    # A narrow lapped edge, with the last rows disappearing inside the shirt.
    lift=.00176+roll*.00092+.00024*np.cos(z*241.+1.8*t)
    lift-=.0036*np.clip((abs(s)-.0136)/.0016,0.,1.)
    xyz[...,0]+=lift*end-.0018*(1.-end)
    return xyz


def sew(d,yoke,blue):
    rng=np.random.default_rng(7633);blue=np.asarray(blue)
    pos=[];tri=[];tex=[];data=[];col=[];cnt=0
    def add(xyz,faces,uv,c,zone=0,rough=.81):
        nonlocal cnt
        x=xyz.reshape(-1,3);q=c.reshape(-1,c.shape[-1]);n=len(x)
        if q.shape[1]==3:q=np.c_[np.broadcast_to(q,(n,3)),np.full(n,rough)]
        pos.append(x);tri.append(faces+cnt);tex.append(uv.reshape(-1,2));col.append(q)
        data.append(np.broadcast_to(np.float32([zone,0.]),(n,2)));cnt+=n
    add(*yoke)
    # Back seam, far from the view. Texture ratios compensate for a changing
    # circumference, while the central body stays close to a real linen cut.
    t,z=np.meshgrid(np.linspace(-np.pi,np.pi,190),np.linspace(-.063,.348,166))
    dye=(1.03+.032*np.sin(7*t+31*z)-.042*np.cos(9*t-14*z)+.028*np.cos(59*z-.7*t))
    dye*=1.-.112*np.exp(-((z+.044)/.0027)**2)
    dye*=1.-.133*np.exp(-((np.abs(t*.18-centre(z))-.015)/.0029)**2)
    add(drape(z,t),grid(*z.shape)[:,::-1],np.stack((t*.84,-z*4.68),-1),dye[...,None]*blue,1)
    s,z=np.meshgrid(np.linspace(-.0156,.0156,32),np.linspace(-.062,.311,244))
    pigment=1.044+.053*np.cos(z*37.)-.14*np.exp(-((abs(s)-.00955)/.00087)**2)
    pigment-=.28*np.clip((abs(s)-.0133)/.0015,0.,1.)
    for h in BUTTONS:pigment-=.33*np.exp(-((z-h)/.0095)**4-(s/.0017)**2)
    add(facing(z,s),grid(*z.shape)[:,::-1],np.stack((s*4.7+.3,-z*4.7),-1),pigment[...,None]*blue,2)
    # Short rounded lengths of yarn; bases dive into the placket, preventing
    # a free-hanging ladder when looking down along the buttons.
    def filament(line,r,tint):
        axis=unit(np.gradient(line,axis=0));side=unit(np.cross(axis,[1.,0.,0.]));depth=np.cross(axis,side)
        a=np.linspace(0,np.pi*2,7)[None,:,None]
        shell=line[:,None,:]+r*(np.cos(a)*side[:,None,:]+np.sin(a)*depth[:,None,:])
        uv=np.stack(np.meshgrid(np.linspace(0,.01,7),np.linspace(0,.015,len(line))),-1)
        add(shell,grid(len(line),7)[:,::-1],uv,tint,4,.63)
    for sign in (-1.,1.):
        for start in np.arange(-.055,.305,.00341):
            v=np.linspace(0,1,6);z=start+.00262*v
            line=facing(z,sign*.0098+rng.uniform(-.00017,.00017));line[:,0]+=.00047*np.sin(v*np.pi)-.00023
            filament(line,.00015,blue*rng.uniform(1.46,1.94))
    # Four small, dished buttons with turned outer wall and a recessed centre.
    for i,h in enumerate(BUTTONS):
        dx=.00043;origin=facing(h,0.)
        right=unit((facing(h,dx)-facing(h,-dx))[None])[0]
        axis=facing(h+dx,0.)-facing(h-dx,0.);axis-=right*np.dot(axis,right)
        axis=unit(axis[None])[0];out=np.cross(right,axis)
        def patch(u,v,w):
            return origin+u[...,None]*right+v[...,None]*axis+np.asarray(w)[...,None]*out
        r,a=np.meshgrid(np.array([.00003,.00138,.00295,.00355,.00412,.00464,.00495,.00519,.00522,.00513,.00491,.00004]),np.linspace(0,2*np.pi,57))
        z=np.broadcast_to([.002,.00209,.00215,.00231,.00272,.0028,.0027,.00222,.0012,.00052,.00016,.00018],a.shape)
        u,v=r*np.cos(a),r*np.sin(a)
        nacre=(.921+.061*np.sin(a*3+13.*r)+.06*np.cos(5*a+476.*r)-.18*(z<.00076))
        tone=nacre[...,None]*[.679,.599,.481]
        for su in (-1,1):
            for sv in (-1,1):
                tone*=1.-.88*np.exp(-((u-su*.00112)**2+(v-sv*.00112)**2)/.00076**2)[...,None]
        add(patch(u,v,z),grid(*a.shape)[:,::-1],np.stack((u,v),-1)*17.,tone,3,.32)
        for sign in (-1.,1.):
            l=np.linspace(-1.,1.,11);thread=patch(.00112*l,.00112*l*sign,.00176+(.00084+.00017*sign)*np.cos(l*np.pi*.5))
            filament(thread,.00021,blue*1.72)
    return encode(Path(d)/'SM_Shirt.bin',np.vstack(pos),np.vstack(tri),uv=np.vstack(tex),uv1=np.vstack(data),c=np.vstack(col))
