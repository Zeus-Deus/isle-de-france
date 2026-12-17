"""Conservative native view check for rebuilding hanging foliage. Preserve
pose, noon-independent solar state, light gaps and the silhouette behind it.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route'] and m['route'] in ('crown','roots','back','walk','reverse','shade','custom')
assert m['working_hdr'] and n['working_hdr'] and m['instances']==n['instances']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert r[k]==s[k]
a,b=[cv2.imread(str(path/'view_00000.png')).astype('f')[:,:,::-1]for path in(p,q)]
area=(slice(0,902),slice(0,None)) if m['route']=='crown'else (slice(0,563),slice(0,None))
def stats(im):
 c=im[area];l=c@np.float32([.213,.715,.072]);dark=l<127;sky=(l>147)&(c[:,:,2]>c[:,:,0]+14);d=cv2.GaussianBlur(l,(0,0),1.45)-l
 return np.array([dark.mean(),sky.mean(),np.abs(d).mean(),l.mean(),np.mean(l<5.)])
x,y=map(stats,(a,b));change=(abs(a-b).mean(2)>17);print('canopy & shade, sky gaps, fine detail, mean, dark clipping / strongly changed area',m['route'],np.round([x,y],4),np.round(change[area].mean(),5))
assert change.mean()>.00036 and y[4]<x[4]+.007,'unmodified or black silhouettes'
if m['route']=='crown':
 assert .61*x[0]<y[0]<1.36*x[0] and y[1]>.61*x[1] and y[2]>.90*x[2] and change[area].mean()>.042,'no fine needles or closed sky'
else: assert abs(y[3]-x[3])<15. and abs(y[1]-x[1])<.082,'lost field of view'
