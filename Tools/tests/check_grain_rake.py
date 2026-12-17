"""Compare a physically less compacted upper berm with its pitted trial.
Keep the far shadow and fine sand; remove excessive pitting in the closeup.
"""
from pathlib import Path
import sys,numpy as np,cv2,json
p,q=map(Path,sys.argv[1:]);cases=[json.loads((x/'take.json').read_text())for x in (p,q)];assert all(k['route']=='feet' and k['w']==1920 and k['h']==1080 for k in cases)
def probe(t):
 c=cv2.imread(str(t/'view_00000.png'))[48:520,263:1530].astype('f');y=c@np.float32([.072,.715,.213]);f=cv2.GaussianBlur(y,(0,0),1.2);m=cv2.GaussianBlur(y,(0,0),5.);d=cv2.GaussianBlur(y,(0,0),20.)
 return np.array([np.median(y),*np.percentile(abs(y-f),[50,90,99]),np.median(abs(f-m)),np.median(abs(m-d)),np.mean((y>243)|(y<8))])
a,b=map(probe,(p,q));print('Dry sand luminance, fine P50/90/99, meso, coarser contrast, clipping',np.round([a,b],3));assert .65*a[1]<b[1]<.93*a[1] and b[3]<a[3] and .56*a[4]<b[4]<a[4] and b[-1]<.025,'pocked floor or over-softened grains'
assert 166<b[0]<202 and b[5]>.8*a[5]
