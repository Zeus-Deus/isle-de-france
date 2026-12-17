"""Track the reef line as a standing eye sees it, not via a horizon mask.
Same clock, sea, sky, camera as the original; count interrupted runs,
variation up/down the line, and spectral contrast on both sides of the break.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
cv2.setNumThreads(1)

def sample(p):
 m=json.loads((p/'take.json').read_text());pose=list(csv.DictReader((p/'route.csv').open()));assert m['w']==1920 and m['h']==1080 and m['route']=='line' and m['frames']==138
 motion=[];core=[];groups=[]
 for i in range(0,m['frames'],2):
  rgb=cv2.imread(str(p/f'view_{i:05d}.png'))[529:597,232:1181,::-1].astype('f');y=rgb@np.float32([.213,.715,.072]);h=1+np.argmin(np.diff(y[:20].mean(1)));assert 5<=h<=15
  air=y[h+2:h+11];u=air.max(0);j=np.argmax(air,axis=0);q=u>181;motion.append(u);core.append(air)
  basin=rgb[h:h+3].mean((0,1));flat=rgb[h+20:h+42].mean((0,1));groups.append([q.mean(),np.mean((air>181.).sum(0)>=2),j[q].std(),np.mean(~q[:-2]&~q[1:-1]&~q[2:]),np.mean(air>241.),basin[2]-basin[0],flat[1]-flat[0],np.median(y[0:5]),np.mean(y[h+18:h+42])])
 # A foam remnant should stay visible without freezing the following crest.
 c=np.array(core);a=np.array(motion)>181.;past=(a[6:]&a[:-6]).sum()/max(1,a[:-6].sum());r=np.r_[np.median(groups,axis=0),past,np.median(np.std(motion,axis=0))]
 print(p.name,'surf: broken / thick / spread / gaps / clip / blue / turquoise / air / shoal / persists / variation',r.round(5));return r,[[row[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split()]for row in pose]
(a,x),(b,y)=map(sample,map(Path,sys.argv[1:]));assert x==y
assert b[1]>1.095*a[1] and b[2]>1.05*a[2] and .062<b[0]<.62,'seam on horizon, no variation in crest thickness'
assert b[3]>.243 and b[4]<.018 and b[5]>18. and b[6]>12.,'foamy band, blown line, no colour separation'
assert max(abs(b[7:9]-a[7:9]))<6 and b[10]>.86*a[10] and .39<b[9]<.94,'muted lagoon or frozen edge'
