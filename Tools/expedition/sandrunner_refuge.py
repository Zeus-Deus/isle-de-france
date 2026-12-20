"""A curl of salt-stripped bark. Place unrotated at the resident's home XYZ."""
from pathlib import Path
import re
import numpy as np
from numpy import sin,cos
from sandrunner_shape import Sculpt


def surface():
    # Read the same small baked section as the native contact solver. Neither
    # the runtime nor the recipe depends on a separate heightmap or the editor.
    source=(Path(__file__).resolve().parents[2]/'Source/Morne/SandFooting.h').read_text()
    field=np.array([[int(v) for v in s.split(',')] for s in re.findall(r'\{([0-9,]+)\},',source)])*1.e-6
    assert field.shape==(47,31)
    def height(x,y):
        u=(x+240.)/38.
        i=np.floor(u).astype(int);a=u-i
        left,right=field[i],field[i+1]
        v=(1.96+y*.001-left[...,0]*(1.-a)-right[...,0]*a)/.0358490566
        j=np.floor(v).astype(int)+1;b=v-j+1.
        assert np.min(i)>=0 and np.max(i)<46 and np.min(j)>0 and np.max(j)<30
        low=field[i,j];high=field[i+1,j+1]
        return 1000.*(low+(high-low)*np.minimum(a,b)+(field[i+1,j]-low)*np.maximum(0.,a-b)
                      +(field[i,j+1]-low)*np.maximum(0.,b-a))
    origin=height(0.,0.)
    return lambda x,y:height(x,y)-origin


def refuge(lib):
    a=Sculpt();a.rig=(0,1);floor=surface();rng=a.rng
    # The grain runs across the curl. A torn lip and spiralling ribs keep the
    # overhang irregular while the mouth and toe corridor remain clear.
    def profile(x,t):
        y=t*(107.+4.*sin(x*.024)+3.*cos(t*3.+x*.011))-5.*sin(x*.021)+.051*x
        h=72.-72.*t**4+4.*cos(x*.023+t)+2.*sin(4*t-x*.028)
        z=floor(x,y)+h
        depth=12.8+3.*sin(17.*t+x*.012)+1.2*cos(x*.044-40.*t)+2.*sin(x*.027+t)
        return y,z-4.,depth
    rings=[]
    for t in np.linspace(-1.,1.,51):
        left=-121.+10.*sin(t*6.)+2.*sin(t*28.)
        right=114.+26.*sin(4.5*t+.21)+9.*cos(11.*t)+5.*sin(32.*t)+1.32*sin(67*t)+.96*cos(98*t)
        x=np.linspace(left,right,31)
        y,z,d=profile(x,t)
        rings.append(np.vstack([np.c_[x,y,z],np.c_[x,y,z+d][::-1]]))
    def wood(x,y,z,u,v):
        fiber=sin(187*v+sin(18*v)+2*u)+.73*sin(402*v-6*u)+.4*sin(71*v+u)
        shade=np.where(u<.5,.51,1.)
        return np.array([146,109,75])*((.91+.079*fiber+.1*sin(6.4*u+7*v))*shade)[:,None]
    a.loft(np.array(rings),wood,.73,(2.21,1.34),plate=True)
    for j in range(24):
        t=rng.uniform(-.91,.91)
        x=np.linspace(rng.uniform(-110,5),rng.uniform(43,94),11)
        y,z,d=profile(x,t+.01*sin(.022*x))
        r=rng.uniform(.68,1.97)
        a.tube(np.c_[x,y,z+d-.22],r*np.array([.18,.79,1,1,.78,.97,1,.99,1,.74,.1]),
               [108,75,46] if j%3 else [193,161,118],6,.75,.72,(.15,1.))
    # Fold-over, broken ends beyond the back of the chamber.
    for y in (-72,-35,-5,28,59):
        x=-110+rng.uniform(-6.,3.);z=floor(x,y)
        a.tube([[x,y,z-1],[x-8,y,z+22],[x-6,y+1,z+42],[x,y+1,z+64]],
               [15,19,17,14],[77,54,34],10,.81,.76)
    for j in range(13):
        side=(-1)**j
        x=np.linspace(-68+rng.uniform(-26,12),rng.uniform(98,152),10)
        t=side*rng.uniform(.64,.92)
        y,z,d=profile(x,t+.055*sin(.018*x+4*t))
        a.tube(np.c_[x,y,z+d+1.6*sin(.09*x)],np.linspace(1.7,.32,len(x)),
               [179,148,77] if j%2 else [125,99,51],6,.29,.71)
    # A forked twig flanks the mouth, with the old run winding past it.
    a.rig=(0,1)
    def lay(x,y,h):return np.c_[x,y,floor(x,y)+h]
    x=np.linspace(65.,267.,17);y=132.+.08*x+7.*sin(x*.033)
    a.tube(lay(x,y,3.8+1.2*sin(x*.034)),np.linspace(6.2,2.7,len(x)),[118,82,52],10,.79,.69)
    a.tube(lay(np.array([x[8],193,252]),np.array([y[8],164,180]),np.array([3.8,4.2,.9])),
           [3.,2.1,1.24],[138,97,62],8)
    # Wet pellets in uneven banks and rucked arcs of pale sand. The shadow
    # is cast by the raised lip itself: no dark disc on the existing beach.
    a.rig=(0,0)
    for j in range(96):
        x,y=rng.normal([141 if j<60 else 86,(-1)**j*98],[23,11]);r=rng.uniform(.84,3.1)
        if abs(y)<70 or x>184:continue
        a.bead([x,y,floor(x,y)+.42*r],np.array([1.,.81,.93])*r,
               rng.uniform(.73,1.)*np.array([214,184,139]),7,4,.79)
    advance=110.
    for j in range(12):
        advance+=rng.uniform(15,28)
        for k in range(4):
            if rng.random()<.25:continue
            x=advance+rng.uniform(-6.,6.)+9*(k%2)
            y=(25-17*k)+11*sin(.58*j)+rng.uniform(-3.,3.)
            r=rng.uniform(.72,1.27)
            xs=x+r*np.array([0,1.1,2.5,3.9,5.3]);ys=y+(-1)**k*r*np.array([0,.62,.86,.54,-.24])
            a.tube(lay(xs,ys,.1),r*np.array([.29,.82,.96,.64,.19]),[177,146,101],6,1.,.79)
    a.write(lib,'SM_SandRefuge')
