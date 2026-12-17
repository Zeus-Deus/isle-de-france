"""Audit narrow, eroded surf rather than a thick band undulating as one.
Use consecutive 1080p ungraded game frames with a fixed, standing observer.
"""
import csv,cv2,json,numpy as np,sys
from pathlib import Path
cv2.setNumThreads(1)
def sample(p):
 m=json.loads((p/'take.json').read_text());pose=list(csv.DictReader((p/'route.csv').open()));assert m['w']==1920 and m['h']==1080 and m['route']=='line' and m['frames']==len(pose)==138
 rows=[];shape=[]
 for i in range(0,m['frames'],2):
  c=cv2.imread(str(p/f'view_{i:05d}.png'))[529:597,232:1181,::-1].astype('f');y=c@np.float32([.213,.715,.072]);h=1+np.argmin(np.diff(y[:20].mean(1)));assert 5<=h<=15
  air=y[h+2:h+11];u=air.max(0);j=air.argmax(0);q=u>181;ids=cv2.connectedComponentsWithStats(q.reshape(1,-1).astype('uint8'),8)[2][1:,2];shape.append(u)
  rows.append([np.percentile(ids,90),np.max(ids),np.mean(q),np.mean((air>181.).sum(0)>=2),j[q].std(),np.mean(air>241.),np.mean(y[h+18:h+42])])
 out=np.r_[np.median(rows,0),np.median(np.std(shape,axis=0))];print(p.name,'run P90, longest, white, multiple, height SD, clipped, sea, motion',out.round(5));return out,[[r[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split()]for r in pose]
(a,x),(b,y)=map(sample,map(Path,sys.argv[1:]));assert x==y
assert b[0]<a[0]*.93 and .30<b[2]<.441 and b[3]<a[3]*.91,'broad foam patches do not erode'
assert b[3]>.172 and b[4]>1.13 and b[5]<.01 and b[7]>17. and abs(b[6]-a[6])<2.,'lost foam, movement or natural water'
