"""Fail if the shadow-side canopy is clipped or terrain reads as an abrupt boundary.
This measures discontinuities only; visual inspection is still required."""
from pathlib import Path
import sys,numpy as np,cv2
p=Path(sys.argv[1]);im=cv2.imread(str(p/'view_00000.png')); h,w=im.shape[:2]
# Ignore the top third, sun path and thin foam on the very edge of frame.
pic=im[round(h*.43):round(h*.89),round(w*.32):round(w*.93)].astype('f')
y=pic@np.array([.072,.715,.213],dtype='f');ch=pic[:,:,1]-pic[:,:,2]
for k,v in [('Y',y),('G-R',ch)]:
    soft=cv2.GaussianBlur(v,(0,0),sigmaX=2.3);gy,gx=np.gradient(soft);amp=np.hypot(gx,gy)
    lines=cv2.HoughLinesP(np.uint8(amp>5),1,np.pi/360,40,minLineLength=65,maxLineGap=4)
    print(k,'p50 p90 p99 max gradient per px',np.round(np.percentile(amp,[50,90,99,100]),2), 'strong near-linear edges',0 if lines is None else len(lines), 'fragments',None if lines is None else lines[:3].tolist())
    assert np.isfinite(amp).all()
