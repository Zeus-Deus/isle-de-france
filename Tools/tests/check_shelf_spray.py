"""Check a body-height aperture for foam, not procedural opacity. View
fitted for a correctly projected, moving crest over deep, non-white water.
No change to the spectator, deep horizon or dry side of the beach allowed."""
from pathlib import Path
import sys,cv2,numpy as np,csv,json
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='line' and m['frames']==n['frames']==138
poses=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(i[k]==j[k]for i,j in zip(*poses) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
def survey(path):
 v=[];airy=[]
 for i in range(0,m['frames'],3):
  img=cv2.imread(str(path/f'view_{i:05d}.png'));a=img[533:562,232:1181,::-1].astype('f');y=a@np.array([.213,.715,.072],'f');h=np.argmin(np.diff(y.mean(1)))+1
  deep=y[h:h+4];edge=y[h+4:h+14];air=edge.max(0);airy.append(air);crest=air>178;v.append([np.mean(air>178),np.mean(deep),np.percentile(edge,97)-np.median(deep),np.std(air),np.mean(abs(np.diff(air))),np.mean(edge>240.)])
 return np.r_[np.median(v,axis=0),np.median(np.std(airy,axis=0))]
a,b=map(survey,(p,q));print('Crest cover, deep Y, white amplitude, spatial SD, pixel deltas, clip, temporal SD',np.round([a,b],3))
assert .015<b[0]<.69 and b[3]>a[3]*1.17 and b[4]>.77*a[4] and b[6]>1.17*a[6],'still an unbroken deep-water stripe'
assert b[5]<.04 and b[2]>37. and abs(b[1]-a[1])<10.,'over-white horizon or missing depth'
