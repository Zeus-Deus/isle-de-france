"""Dark linen hem and complete, gently moving silhouette for first-person shadows.
Local Z is height above the hip; shadow-only pieces are never cut into the main camera.
"""
from pathlib import Path
import numpy as np,sys
from mesh import grid,encode
from scipy.interpolate import PchipInterpolator


def shape(profile,n,rings,colour,cloth=0):
    z,x,a,b=np.array(profile).T
    u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(z[0],z[-1],rings));t=u*np.pi*2
    def along(s):return PchipInterpolator(z,s)(v)
    wave=np.sin(18*t+.43*np.sin(3*t)+v*3.1)+.67*np.cos(11*t-5*v)+.73*np.cos(5*t+v*13.)
    pleat=np.sin(v*97.+np.sin(t*5.)*2.35+np.cos(t*2.3))*np.exp(-abs(v-.043)*14)
    corr=cloth*(wave*.0021+.0041*pleat)
    p=np.stack([along(x)+(along(a)+corr)*np.cos(t),(along(b)+corr)*np.sin(t),v+.004*cloth*np.sin(3*t)],axis=-1)
    uv=np.stack([u*2.74,-v*3.2],axis=2)
    c=np.empty((rings,n+1,4));c[:,:,:3]=np.array(colour)*(1.+(.071*wave+.15*pleat)*cloth)[:,:,None];c[:,:,3]=.81
    c[:3,:,:3]*=.63
    return p.reshape(-1,3),grid(rings,n+1)[:,[0,2,1]],uv.reshape(-1,2),c.reshape(-1,4)


def build(d):
    indigo=[.105,.186,.221]
    def save(name,*parts):
        p,t,uv,c=map(list,zip(*parts));at=0
        for i,k in enumerate(p):t[i]=t[i]+at;at+=len(k)
        print(name,encode(d/(name+'.bin'),np.vstack(p),np.vstack(t),uv=np.vstack(uv),c=np.vstack(c)))
    # A continuous sand-coloured yoke overlaps both leg tops; gather it behind
    # the shirt at the waist. The downward camera must not see the open cut plane.
    yoke=shape([[-.144,-.028,.079,.156],[-.126,-.018,.107,.177],[-.102,-.007,.129,.19],
                [-.074,-.005,.139,.195],[-.051,-.002,.14,.196],[-.022,0,.135,.187],
                [.022,0,.133,.182],[.036,0,.127,.176]],120,48,[.46,.37,.242],.62)
    import linen
    print('SM_Shirt',linen.sew(d,yoke,indigo))
    from shadow import sculpt
    bust,_=sculpt(shape,indigo)
    save('SM_ShadowBust',*bust)
    import arm
    print('SM_ShadowArm',arm.sew(d))

if __name__=='__main__':build(Path(sys.argv[1]))
