"""Expose the same level-zero crest and colour bands to the moving hull.
The depth reader is separate: the colour-band proxy saturates in deep water.
"""
from pathlib import Path
import sys,struct
from PIL import Image
import numpy as np


def bake(source,dest):
    with Image.open(source/'T_Sounding.png') as image:
        assert image.size==(4096,2048) and image.mode=='RGBA'
        net=np.asarray(image)
        x,y=-800,-1056
        w,h=1088,1120
        u,v=x+2048,y+1792
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:
            f.write(struct.pack('<4siiII',b'CAP1',x,y,w,h))
            np.ascontiguousarray(net[v:v+h,u:u+w,:2]).tofile(f)


if __name__=='__main__':bake(*map(Path,sys.argv[1:]))
