"""A dry root cell should read as different from bright sand, not merely darker.
Compare the same actual UE floor shot and the same part of the unscuffed beach."""
from pathlib import Path
import numpy as np,cv2,csv,json,sys
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert n['route']==m['route'] and n['w']==m['w']==1920 and n['h']==m['h']==1080
r=[next(csv.DictReader((x/'route.csv').open()))for x in (p,q)]
for k in ('x','y','yaw','pitch','world','sun'):assert abs(float(r[0][k])-float(r[1][k]))<.01
assert abs(float(r[0]['eyez'])-float(r[1]['eyez']))<5.
def frame(t):
 rgb=cv2.imread(str(t/'view_00000.png'))[490:1000,164:1760].astype('f');b,g,r=rgb.transpose(2,0,1);y=b*.072+g*.715+r*.213
 return np.array([np.median(y),np.mean((r>b*1.35)&(y<107)),np.mean(y<15),np.std(y-cv2.GaussianBlur(y,(0,0),2.1)),np.std(y)])
a=frame(p);b=frame(q);print('Luma / warm low / clipped / micro / spatial',a.round(4),b.round(4))
if n['route']=='floor':assert .66*a[0]<b[0]<.956*a[0] and b[1]>a[1]+.045 and b[2]<.026 and b[3]>.87*a[3],'thin or uniform mat, or flattened all grain'
elif n['route']=='detail':assert abs(b[0]-a[0])<4 and abs(a[1]-b[1])<.025,'forest litter leaked to the beach'
else:raise ValueError(n['route'])
