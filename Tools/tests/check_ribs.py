"""At body height a lava flow must not read as a ruled stack of shelves.
Inspect intermediate frequencies of the actual rendered wall, retaining both
horizontal ledges and stronger irregular vertical fractures.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='back' and m['w']==n['w']==1920
u,v=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(abs(float(u[k])-float(v[k]))<.01 for k in ('eyex','eyey','yaw','pitch','world','sun'))
def study(d):
 a=cv2.imread(str(d/'view_00000.png'),0)[236:422,891:1140].astype('f');a-=cv2.GaussianBlur(a,(0,0),14)
 s=np.abs(np.fft.rfft2(a*np.outer(np.hanning(len(a)),np.hanning(a.shape[1]))))**2;fy,fx=np.meshgrid(np.fft.fftfreq(len(a)),np.fft.rfftfreq(a.shape[1]),indexing='ij');band=(np.hypot(fx,fy)>.045)&(np.hypot(fx,fy)<.32);h=(abs(fy)>abs(fx)*2.1)&band;t=(abs(fx)>abs(fy)*2.1)&band
 return np.array([s[h].sum()/s[band].sum(),s[t].sum()/s[band].sum(),a.std(),cv2.GaussianBlur(a,(0,0),2.5).std()])
a,b=map(study,(p,q));print('Bench and vertical power, local / intermediate contrast',np.round([a,b],3))
assert .155<b[0]<.914*a[0] and b[1]>.95*a[1] and b[1]<.47,'horizontal courses dominate the buttress'
assert b[2]>.85*a[2] and b[3]>.87*a[3],'blurred the whole escarpment'
