"""A cyclic nearshore material transport bake. All displacements refer to
world metres. At runtime a query at the *current* free surface will pull back
to two release times in a continuous trajectory; never blend the coordinates
of the discontinuous reset itself. No surface colour or light is cached here.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image


def travel(d):
    p=Path(d);n=512;dt=24./n;dx=.0625
    cv2.setNumThreads(3)
    a=cv2.imread(str(p/'T_Channels.png'),-1).reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)
    vel=np.stack((a[:,:,:,1],a[:,:,:,0]),axis=-1).astype('f')*(4./255.)-2.
    y,x=np.indices((128,512),dtype='f');grid=np.stack((x,y),axis=2)
    def interpolate(field,lookup):
        return cv2.remap(field,lookup,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    offsets=np.zeros((128,512,4),'f');atlas=np.empty((n,128,512,4),'u1')
    # Second-order departure point. The next surface texel carries the label
    # of the fluid which reached it, not velocity times age. Advection clamps
    # to the outer cells; the shader blends outside the hydraulic boundary.
    for i in range(-16,n):
        now=vel[i];prev=vel[i-1]
        mid=grid-now*(dt*.5/dx)
        back=interpolate((now+prev)*(-dt*.5),mid)
        incoming=interpolate(offsets,grid+back/dx)
        offsets=incoming+np.concatenate((back,back),axis=2)
        if i%16==0:offsets[:,:,:2]=0.
        if i%16==8:offsets[:,:,2:]=0.
        if i>=0:atlas[i]=np.uint8(np.clip((offsets/1.76+.5)*255.+.5,0,255))
    assert np.mean((atlas==0)|(atlas==255))<.0004
    im=atlas.reshape(32,16,128,512,4).transpose(0,2,1,3,4).reshape(4096,8192,4)
    Image.fromarray(im).save(p/'T_FilmFlow.png',compress_level=2)
    print('Transport: 512 hydraulic instants; 2 x 16 staggered steps, saturated',np.mean((atlas==0)|(atlas==255)))


if __name__=='__main__':travel(Path(sys.argv[1]))
