"""Encode physical height in the small, sampled grove. Red and green hold
an unsigned 16-bit pair; decoding is linear so filtering is well-defined.
Blue and alpha store finer weathering and accumulation around the flare.
"""
from pathlib import Path
import sys
import numpy as np
import cv2
from PIL import Image
from tideline import Ground


def build(d):
    g=Ground(d);w,h=4096,1024
    x=(np.arange(w,dtype=float)+.5)/32.-64.;y=(np.arange(h,dtype=float)+.5)/32.-4.
    layer=np.zeros((h,w,4),'u1')
    # The upper metre is below/above the walk envelope; bound the lookups
    # in the material, never smear a seam back across the end of the grove.
    for i in range(0,h,64):
        xx,yy=np.meshgrid(x,y[i:i+64]);z=g.height(xx,yy)
        q=np.uint16(np.clip((z+.5)/4.,0.,1.)*65535.+.5)
        layer[i:i+64,:,0]=q>>8;layer[i:i+64,:,1]=q&255
    r=np.random.default_rng(6255);cv2.setNumThreads(3)
    wind=cv2.resize(r.standard_normal((180,454)).astype('f'),(w,h),interpolation=cv2.INTER_CUBIC)
    burrow=cv2.resize(r.standard_normal((58,176)).astype('f'),(w,h),interpolation=cv2.INTER_CUBIC)
    a=cv2.imread(str(d/'T_Drift.png'),-1)[1024:2048]
    layer[:,:,2]=np.uint8(np.clip(126+48*wind+39*burrow,0,255))
    layer[:,:,3]=np.uint8(np.clip(42+.45*a[:,:,0]+.26*a[:,:,3]+27*wind-23*burrow,0,255))
    Image.fromarray(layer).save(d/'T_Datum.png',compress_level=2)
    print('Grove height for filao roots:',w,h)


if __name__=='__main__':build(Path(sys.argv[1]))
