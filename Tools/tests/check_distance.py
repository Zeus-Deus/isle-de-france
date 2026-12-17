"""Eye-height seascape. Investigate serration and area of the light-breaking
edge, depth behind it, and elevation of the furthest curtain of water. Do not
move the viewing position or place an overlay on the screen."""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route']=='line' and m['w']==n['w']==1920 and m['h']==n['h']==1080
imgs=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_COLOR)[533:572,165:1340,::-1].astype('f') for path in (p,q)]
def track(a):
 rgb=cv2.GaussianBlur(a,(3,1),sigmaX=1.)
 y=rgb@np.array([.213,.715,.072],dtype='f');j=np.argmin(np.diff(y.mean(1)))+1;assert j in range(5,11)
 dark=y[j:j+4];white=y[j+3:j+14];sea=rgb[j:j+3];blue=sea[:,:,2]-sea[:,:,0];scarp=abs(np.diff(y.mean(1)))[:12].max()
 sky=y[:3].mean();return np.array([scarp,sky-dark.mean(),np.percentile(blue,50),np.mean(np.max(white,axis=0)>184.),np.percentile(white,92)-np.median(dark)])
a,b=map(track,imgs);print('steepest horizon fall, sky-sea, blue bias, white columns, foam contrast',a.round(3),b.round(3));assert b[0]<.93*a[0] and b[1]>36 and b[2]>15,'excessively harsh or missing deep band'
assert .028<b[3]<.67 and b[4]>51,'no natural broken breaker edge'
