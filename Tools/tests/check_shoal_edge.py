"""A screen-space refraction must not stretch the last row of the game
viewport into vertical streaks. Compare with the real flat-ray control; also
require off-axis refraction to survive further inside the frame.
"""
from pathlib import Path
import sys,cv2,csv,json,numpy as np
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['refract']==1 and n['refract']==0 and m['route']==n['route']=='water' and m['w']==n['w']==1920 and m['working_hdr'] and n['working_hdr']
a,b=[next(csv.DictReader((d/'route.csv').open()))for d in (p,q)]
for key in 'eyex eyey eyez yaw pitch roll world sun'.split():assert a[key]==b[key]
x,y=[cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_GRAYSCALE)[::-1,589:1890].astype('f')for d in(p,q)]
def inspect(q):
    dy=abs(np.diff(q[:8],axis=0)).mean();dx=abs(np.diff(q[:8],axis=1)).mean();corr=np.corrcoef(q[0],q[6])[0,1]
    return np.array([dy,dx,corr,dy/dx])
r,s=inspect(x),inspect(y);arc=abs(x[234:592,81:925]-y[234:592,81:925]);print('Border variation Y X / vertical repeat / ratio, normal-control, interior offset',np.round([r,s],4),np.mean(arc>6.))
assert r[0]>.64*s[0] and r[2]<.978 and .66*s[3]<r[3]<1.64*s[3],'offscreen ray stretched the edge of the image'
assert np.mean(arc>6.)>.124,'turning all offsets off is not a fix'
