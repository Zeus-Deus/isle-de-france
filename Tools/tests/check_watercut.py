"""With a fixed downward-facing take, quantify the saturated-blue gap
between the bore and the pale sand. Keep specular energy, subpixel-scale
variation, and the same poses. Not a generic colour-desaturation test."""
from pathlib import Path
import sys,json,cv2,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route']=='wash' and m['w']==n['w']==1344 and m['h']==n['h']==756 and m['frames']==n['frames']==171
for a,b in zip(*[list(csv.DictReader((x/'route.csv').open())) for x in (p,q)]):
 assert all(a[t]==b[t]for t in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'))
def probe(f):
 w=[];loss=[]
 for i in [*range(76,99,2),101,104,121,154]:
  a=cv2.imread(str(f/f'view_{i:05d}.png')).astype('f');roi=a[132:621,728:1290];b,g,r=roi.transpose(2,0,1);y=.21*r+.715*g+.075*b
  dark=((b-r)>9)&(b>g-7)&(y<125);q=cv2.morphologyEx(dark.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,4),'u1'));k,_,rows,_=cv2.connectedComponentsWithStats(q)
  w.append([np.mean(dark),max(rows[1:,2],default=0),np.mean(y>185.),np.std(y-cv2.GaussianBlur(y,(0,0),3.))]);loss.append(np.percentile(a[100:626,490:647].min(2),92))
 return np.array([*np.percentile(w,80,axis=0),np.median(loss)])
a=probe(p);b=probe(q);print('Blue lip fraction / maximum length / foam brights / local texture / glint p92:',a.round(5),b.round(5));assert b[0]<a[0]*.78 and b[1]<a[1]*.82,'hard blue cut persists'
assert b[2]>a[2]*.74 and b[3]>a[3]*.71 and b[4]>a[4]*.96,'dimmed or smeared'
