"""Detect angular opaque facets in a fixed 1600 x 900 knee-deep view."""
from pathlib import Path
import sys,numpy as np,cv2

def count(p):
    im=cv2.imread(str(Path(p)/'view_00000.png')); h,w=im.shape[:2]; assert (w,h)==(1600,900)
    rgb=im[round(h*.43):round(h*.89),round(w*.32):round(w*.93)].astype('f')
    ch=rgb[:,:,1]-rgb[:,:,2]; grid=cv2.GaussianBlur(ch,(0,0),sigmaX=2.3);gy,gx=np.gradient(grid)
    edges=np.uint8(np.hypot(gx,gy)>5); lines=cv2.HoughLinesP(edges,1,np.pi/360,40,minLineLength=65,maxLineGap=4)
    return len(lines) if lines is not None else 0

if __name__=='__main__':
    original,current=map(count,sys.argv[1:]);print('Long linear colour boundaries inside the shallows:',original,'to',current)
    assert current<original*.33,'large unnatural edges in water colour'
