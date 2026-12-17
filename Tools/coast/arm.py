"""One relaxed right arm. +X points ahead, +Y faces out from the body,
-Z hangs from the shoulder. The left arm is mirrored by the actor. Metres.
A washed sleeve ends in a loose folded cuff, with short forearm, wrist,
soft palm, separate curved fingers, cuticles and nails. No head in view.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from mesh import grid,encode


def sew(directory):
    p=[];t=[];tc=[];tags=[];colours=[];start=0
    def add(xyz,faces,uv,ident,colour,rough):
        nonlocal start
        n=xyz.size//3
        p.append(xyz.reshape(n,3));t.append(faces+start);start+=n
        tc.append(uv.reshape(n,2))
        tags.append(np.tile([ident,0.],(n,1)))
        rgb=np.broadcast_to(colour,xyz.shape).reshape(n,3)
        colours.append(np.c_[rgb,np.broadcast_to(rough,xyz.shape[:-1]).ravel()])

    def fade(q):
        a=np.clip(q,0,1);return a*a*(3.-2.*a)
    def channels(profile,along):
        row=np.asarray(profile,float)
        return np.moveaxis(PchipInterpolator(row[:,0],row[:,1:],extrapolate=True)(along),-1,0)
    def sweep(profile,n,k):
        # z stations list the long axis, centre X,Y and two semidiameters.
        z=np.linspace(profile[0][0],profile[-1][0],n)
        a,z=np.meshgrid(np.linspace(-np.pi,np.pi,k+1),z)
        return a,z,channels(profile,z)
    # Forearm bones curve toward the viewer just below the point of elbow.
    # A deep generous turn-up covers the raw edge, in the shirt's dye.
    cut=[(-.461,.035,.002,.033,.031),(-.459,.034,.002,.044,.039),
         (-.451,.031,0,.048,.042),(-.440,.027,0,.046,.040),
         (-.428,.021,0,.048,.042),(-.421,.018,0,.047,.042),
         (-.417,.016,0,.053,.048),(-.405,.010,0,.055,.048),
         (-.393,.005,0,.053,.047),(-.372,-.006,.002,.057,.049),
         (-.331,-.024,.004,.058,.053),(-.30,-.031,.003,.055,.050),
         (-.274,-.029,.001,.052,.048),(-.229,-.026,0,.063,.056),
         (-.189,-.021,0,.069,.061),(-.124,-.012,0,.079,.068),
         (-.067,-.003,0,.080,.072),(-.021,.001,0,.075,.071),
         (.015,.002,0,.063,.056),(.043,-.004,0,.035,.033),(.052,-.007,0,.001,.001)]
    def sleeve(a,z):
        x,y,rx,ry=channels(cut,z)
        slope=fade((z+.459)/.013)*fade((.043-z)/.08)
        lap=fade((z+.43)/.021);inside=np.clip(-np.cos(a-.43),0.,1.)
        f=11*a+1.93*np.sin(7*a-14*z)+.8*np.sin(29*z-a)
        fold=.0022*np.sin(f+6*z)+.00127*np.cos(18*a+17*z)+.00168*np.cos(6*a-13*z)
        elbow=np.exp(-((z+.282)/.086)**2)
        fold+=(.0032*elbow+.0023)*np.cos(92*z+3*np.cos(a*2)+1.2*np.sin(4*a+26*z))
        fold-=.0026*elbow*inside*np.cos(167*z+np.sin(2*a))
        seam=np.abs(np.arctan2(np.sin(a+.83),np.cos(a+.83)))
        fold+=.0012*np.exp(-((seam-.054)/.027)**2)-.00046*np.exp(-(seam/.043)**2)
        cuff=fade((-.410-z)/.009)
        turn=.00255*np.exp(-((z+.450)/.0025)**2)+.00151*np.exp(-((z+.424)/.0019)**2)
        r=(fold*(.34+.66*lap)+turn)*slope
        z=z+(.0031*np.sin(2*a+.13)+.00127*np.sin(5*a+3*z))*cuff+.0016*np.cos(4*a-z*8)*lap
        shade=1.+.059*np.sin(f+6*z)+.037*np.cos(6*a-13*z)+.067*cuff
        shade*=1.-.145*np.exp(-((z+.419)/.0038)**2)-.265*fade((-.454-z)/.006)
        return np.stack((x+(rx+r)*np.cos(a),y+(ry+r)*np.sin(a),z),axis=-1),shade
    a,z,_=sweep(cut,143,96);xyz,l=sleeve(a,z)
    add(xyz,grid(*a.shape)[:,[0,2,1]],np.stack((a*.39,z*-5.),-1),1,l[...,None]*[.105,.186,.221],.81)
    # Two real rows of running stitches and the inner bound edge.
    for i,station in enumerate((-.4469,-.4439,-.4282)):
        a,b=np.meshgrid(np.linspace(-np.pi,np.pi,377),np.linspace(0,2*np.pi,6))
        z=station+.00039*np.cos(b)
        pts,_=sleeve(a,z);raised=.00012+.00034*np.sin(b)+.0001*np.sin(69.*a)
        pts[...,0]+=raised*np.cos(a);pts[...,1]+=raised*np.sin(a)
        add(pts,grid(*a.shape)[:,[0,2,1]],np.stack((a,b),-1),7,(.88+.17*np.cos(70*a+i))[...,None]*[.19,.265,.277],.78)
    from hand import carve
    carve(add)
    return encode(Path(directory)/'SM_ShadowArm.bin',np.vstack(p),np.vstack(t),uv=np.vstack(tc),uv1=np.vstack(tags),c=np.vstack(colours))

if __name__=='__main__':print('Linen and hand:',sew(Path(sys.argv[1])))
