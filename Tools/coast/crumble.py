"""Dry shore. Individual surface defects are a few mm to 30 cm across.
Build a continuous local height profile at 2.25 mm/sample and prefilter its
slope, not a directional highlight. The material reorients a second copy and
varies the transport weight with the survey and recent contact.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image


def build(d):
    n=2048; pitch=.00225
    rng=np.random.default_rng(116029)
    cv2.setNumThreads(3)
    x=np.arange(n,dtype='f')[None,:];y=x.T
    def noise(s):
        samples=int(n*pitch/s+.5)
        z=rng.standard_normal((samples,samples),dtype='f')
        z=cv2.remap(z,np.broadcast_to((x+.5)*(samples/n), (n,n)),np.broadcast_to((y+.5)*(samples/n),(n,n)),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
        return z/z.std()
    patch=noise(.46); sweep=noise(.16); pressure=noise(.041)
    envelope=np.clip(.72+.26*patch+.27*sweep,.17,1.31)
    # Low gradient wind combs running into a bank of displaced sand.
    a=2*np.pi/n*(x*9.-y*48.)+.62*sweep+.34*noise(.089)
    b=2*np.pi/n*(x*4.-y*39.)+1.26*sweep+.57*noise(.11)
    ride=np.cos(a)*np.clip(.48+.19*patch,0.,1.)+np.cos(b)*np.clip(.52-.19*patch,0.,1.)
    bed=(.00086*ride+.00027*ride**2+.00082*pressure+.00043*noise(.017)+.00023*noise(.0075))*envelope
    bed+=.00125*sweep+.000106*noise(.0042)
    # Small collapses: coherent walls at the sides of each divot, slumped
    # on the seaward end. Conserve displaced material in an uneven lip.
    for _ in range(255):
        x0,y0=rng.integers(0,n,size=2);amp=rng.uniform(.0015,.008)
        w=rng.uniform(.016,.054);l=w*rng.uniform(1.02,2.77);az=rng.normal(.46,1.02)
        radius=int(2.4*l/pitch)+1;axis=np.arange(-radius,radius+1)
        col=(x0+axis[None,:])%n;row=(y0+axis[:,None])%n
        p=(axis*np.cos(az)+axis[:,None]*np.sin(az))*pitch/l
        q=(axis[:,None]*np.cos(az)-axis*np.sin(az))*pitch/w
        radius2=(p+.123*q*q)**2+(q-.134*p*p)**2
        t=np.sqrt(radius2)+.087*pressure[row,col]+rng.normal(0,.009,p.shape)
        heel=np.exp(-1.65*radius2**1.21)
        toe=np.exp(-((t-.97)/.278)**2)*(.73+.14*sweep[row,col]+.19*pressure[row,col])
        bed[row,col]+=amp*(.67*toe*(1.-np.tanh(.94*p))-heel)*np.clip((2.-radius2)*3.,0.,1.)
    # Small calcareous chips with a raised surface and an adjacent hollow,
    # interspersed with dark husks and abandoned pinholes. Sparse pockets, not
    # a uniform salt-and-pepper multiplication of the scan.
    grit=np.zeros((n,n),'f');ticks=np.arange(-8,9,dtype='f')
    for _ in range(229):
        x0,y0=rng.integers(0,n,size=2)
        for i in range(rng.integers(6,57)):
            px,py=rng.normal([x0,y0],[91,35]).round().astype(int)%n
            rows=(py+ticks.astype(int)[:,None])%n;cols=(px+ticks.astype(int))%n
            u,v=rng.uniform(.54,1.9),rng.uniform(.74,2.51);theta=rng.uniform(-np.pi,np.pi)
            cosy,siny=np.cos(theta),np.sin(theta)
            p=(ticks*cosy+ticks[:,None]*siny)/u;q=(ticks[:,None]*cosy-ticks*siny)/v
            shape=np.sqrt((p+.26*np.sin(3.1*q+.76))**2+(q+.13*p)**2)
            profile=np.clip((1.33-shape)*1.6,0.,1.)
            value=rng.uniform(.56,1.)
            defect=rng.uniform(.00074,.00263)*(1. if i%4 else -.7)
            bed[rows,cols]+=defect*(profile-.39*np.exp(-((shape-1.42)*1.46)**2))
            grit[rows,cols]=np.maximum(grit[rows,cols],profile*value)
    # Between shell flour and the actual placed shells: wind-sorted chips.
    # The tide cracks the lip of an old bivalve into several tapered flakes,
    # deposited as a small, loose fan. An infilled notch interrupts the lip.
    # This is material relief only: millimetres of height, not a second beach.
    axis=np.arange(-14,15); xx=axis[None,:]; yy=axis[:,None]
    for _ in range(174):
        x0,y0=rng.integers(0,n,size=2); direction=rng.normal(.31,.77)
        for _ in range(rng.integers(1,7)):
            px,py=rng.normal([x0,y0],[48.,27.]).round().astype(int)%n
            rows=(py+yy)%n;cols=(px+xx)%n
            theta=rng.normal(direction,.73); c,s=np.cos(theta),np.sin(theta)
            u=rng.uniform(3.43,6.51);v=u*rng.uniform(.39,.92)
            p=(xx*c+yy*s)/u;q=(yy*c-xx*s)/v
            rim=np.abs(p)**2.32+np.abs(q+.244*p*p)**1.92
            cracked=np.maximum(rim,.49*p+.34*q+.29*np.sin(p*4.+.72*q))
            profile=np.clip((1.-cracked)*2.1,0.,1.)
            lip=profile*(.73+.24*p+.12*q+.115*np.sin(7.5*p+q))
            dent=np.exp(-2.51*((p-.27)**2+1.39*(q+.2)**2))
            bed[rows,cols]+=rng.uniform(.0028,.0061)*(lip-.24*dent-.185*np.exp(-((rim-1.42)*1.44)**2))
            grit[rows,cols]=np.maximum(grit[rows,cols],profile*rng.uniform(.71,1.))
    # Gusts pick up loose carbonate from the windward hollow and deposit
    # it in the broken lip of a small tongue. A separate seed leaves all
    # the shell fragments in place. The long axes are mostly alongshore.
    # Compute centimetre-scale shapes on a coarser periodic grid, preserve
    # the displaced volume, and let the normal field catch the moving light.
    air=np.random.default_rng(85531)
    wind=np.zeros((n//4,n//4),'f')
    relief=cv2.resize(envelope,wind.shape,interpolation=cv2.INTER_AREA)
    for i in range(187):
        x0,y0=air.integers(0,len(wind),size=2)
        dx=air.uniform(.104,.309);dy=air.uniform(0.092,0.218)
        radius=int(1.95*dx/(pitch*4.))+2
        t=np.arange(-radius,radius+1);cols=(x0+t)%len(wind);rows=(y0+t[:,None])%len(wind)
        heading=air.normal(.157,.48);c,s=np.cos(heading),np.sin(heading)
        u=(c*t+s*t[:,None])*(pitch*4./dx)
        v=(c*t[:,None]-s*t)*(pitch*4./dy)
        arc=v+air.uniform(-.51,.59)*u*u+.119*np.sin(5.3*u+i)
        edge=np.exp(-1.89*u**2)*np.clip(1.-.77*abs(v)**4,0.,1.)
        face=np.exp(-((arc-.28)/.387)**2)*(.89+.14*np.sin(8.*u-i))
        hollow=np.exp(-((arc+.34)/.596)**2)
        face*=edge;hollow*=edge
        wind[rows,cols]+=air.uniform(0.0028,0.0092)*relief[y0,x0]*(face-hollow*face.sum()/hollow.sum())
    wind=cv2.GaussianBlur(np.pad(wind,4,mode='wrap'),(5,5),.69)[4:-4,4:-4]
    bed+=cv2.remap(wind,np.broadcast_to(x*.25,bed.shape),np.broadcast_to(y*.25,bed.shape),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
    # Do not let a single dominant wind direction create ridges in every
    # patch. Sand slip limits microfacets; preserve the tiling seam exactly.
    bed=cv2.GaussianBlur(np.pad(bed,5,mode='wrap'),(5,5),.67)[5:-5,5:-5]
    slopes=[(np.roll(bed,1,axis=i)-np.roll(bed,-1,axis=i))/(pitch*2.) for i in (1,0)]
    rgba=np.stack((.5+slopes[0]/.97,.5+slopes[1]/.97,.5+bed/.024,grit),axis=2)
    Image.fromarray((np.clip(rgba,0.,1.)*255.+.5).astype('u1')).save(d/'T_Crumble.png',compress_level=2)
    print('Crest/wall height mm p1/10/90/99',np.round(np.percentile(bed*1000,[1,10,90,99]),3))


if __name__=='__main__':build(Path(sys.argv[1]))
