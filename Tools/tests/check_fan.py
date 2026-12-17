"""The canopy above the same living shrub must have fine scales and gaps.
Compare the fixed crown pose: foliage should not turn into a wall or disappear.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='crown' and m['w']==n['w']==1920 and m['h']==n['h']==1080
r=[next(csv.DictReader((x/'route.csv').open()))for x in (p,q)]
for k in ('eyex','eyey','eyez','yaw','pitch','world','sun'):assert abs(float(r[0][k])-float(r[1][k]))<.01
x,y=[cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_COLOR).astype('f') for d in (p,q)]
def inspect(pic):
 c=pic[:650,640:1850];b,g,r=c.transpose(2,0,1);y=.21*r+.715*g+.075*b;fibres=(g>b*1.14)&(g>r*.995)&(y>43);daylight=((b>r*1.075)&(b>132))|(y>202);dark=y<12
 high=abs(y-cv2.GaussianBlur(y,(0,0),1.5));return np.array([fibres.mean(),daylight.mean(),dark.mean(),np.mean(high>13),np.percentile(y,40)])
a=inspect(x);b=inspect(y);print('Foliage, gaps, deep shadow, resolved edges, P40',a.round(4),b.round(4));assert .33*a[0]<b[0] and b[2]<.07 and b[1]>.61*a[1] and b[3]>.79*a[3]
assert np.mean(np.abs(x-y)>13)>.015,'new canopy not visible'
