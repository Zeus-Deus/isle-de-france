"""Local sounding insert for the West Shore's instanced volcanic and reef rock.

Bake from decoded faces and the installed site transforms, not from shore colour
or the collision proxy (which ends in waist-deep water). Only rock is stored:
the existing open-water chart still supplies the sand and the distant shelf.
"""
from pathlib import Path
import sys,struct,json
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import maximum_filter1d
from numba import njit
from assets import load
from pilot import raster


@njit
def spread(z):
    # A separable max-plus sweep caps the slope on approaching a wall. It
    # must work on the short fin-protection field only, never on a sounder.
    for row in z:
        for i in range(1,len(row)):row[i]=max(row[i],row[i-1]-.0625)
        for i in range(len(row)-2,-1,-1):row[i]=max(row[i],row[i+1]-.0625)


def bake(dest,site):
    x0,y0,step=-216.,-128.,.125
    w,h=3585,1153
    high=np.full((2*h-1,2*w-1),-16.,np.float32)
    used=0
    for group in json.loads((site/'placement.json').read_text())['stands']:
        if group['mesh'] not in ('SM_Ledge0','SM_Basalt0','SM_Reef0'):continue
        v,t=load(site/(group['mesh']+'.bin'))
        for x,y,z,yaw,pitch,roll,sx,sy,sz in group['poses']:
            rot=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True)
            q=(rot.apply(v[:,:3]*[sx,sy,sz])+np.array([x,y,z])*.01).astype('f')
            if q[:,1].min()>-1.4:continue
            live=q[:,1]<8.;xyz=q[live]
            # Include even narrow spurs between the sample centres. Bind
            # heights to the four corners that will interpolate each cell.
            i,j=np.rint((xyz[:,:2]-[x0,y0])*(2./step)).astype('i').T
            assert i.min()>4 and i.max()<2*w-5 and j.min()>4 and j.max()<2*h-5
            np.maximum.at(high,(j,i),xyz[:,2]);raster(q,t,high,x0,y0,step*.5);used+=1
    assert used>=40
    high[-97:]=-16.
    cap=maximum_filter1d(maximum_filter1d(high,5,axis=1),5,axis=0)[::2,::2].copy()
    # The swimmer may turn either way. Cover the entire 1.8 m turning
    # envelope, then roll off smoothly rather than stepping off a cliff.
    envelope=maximum_filter1d(maximum_filter1d(cap,33,axis=1),33,axis=0)
    spread(envelope);spread(envelope.T)
    assert np.isfinite(cap).all() and cap.min()>=-16. and cap.max()<8.
    data=np.ceil(np.stack((cap,envelope),-1)*500.).astype('<i2')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:
        f.write(struct.pack('<4sIIffffI',b'ROC1',w,h,step,x0,y0,.002,w*h));data.tofile(f)
    print('Inlet rocks',used,'occupied samples',int((cap>-16.).sum()),'bytes',dest.stat().st_size)


if __name__=='__main__':bake(*map(Path,sys.argv[1:]))
