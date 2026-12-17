"""One visible breath and a change of weight. Compare relative head and
chest centres in a genuine stationary 'back' take to cancel gentle camera
motion. Hold the subject at rest, never fit the camera to the silhouette.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
cv2.setNumThreads(1)
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());rr=list(csv.DictReader((p/'route.csv').open()))
assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['body'] and m['frames']==len(rr) and len(rr)>=m['rate']*4.8
assert len(set((x['x'],x['y'],x['yaw'],x['steps']) for x in rr))==1
snap=[]
for j in range(len(rr)):
 f=p/f'view_{j:05d}'
 if f.with_suffix('.bgra').is_file():
  y=np.memmap(f.with_suffix('.bgra'),'u1',mode='r',shape=(1080,1920,4))[643:,:1800,:3].astype('f')@np.float32([.114,.587,.299])
 else:y=cv2.imread(str(f.with_suffix('.png')),0)[643:,:1800].astype('f')
 im=cv2.GaussianBlur(y,(0,0),3.7);lo=np.percentile(im[327:392,973:1107],25);hi=np.percentile(im[282:401,588:739],59)
 assert hi-lo>21
 threshold=lo+.50*(hi-lo)
 seg=(im[:,608:1416]<threshold).astype('u1');n,l,st,c=cv2.connectedComponentsWithStats(seg,8);key=l[378,446]
 assert key and st[key,4]>14000
 mask=l[st[key,1]:]==key
 def across(x):
  _,col=np.nonzero(mask[x[0]:x[1]]);return np.mean(col),len(col)/(x[1]-x[0])
 h,a=across((23,38));shoulders,b=across((92,115));hips,c=across((151,181))
 snap.append([h-hips,shoulders-hips,a,b,c])
x=np.array(snap);motion=np.ptp(np.percentile(x,[5,95],axis=0),axis=0);med=np.median(x,axis=0);print('Head/chest relative to torso; head/shoulder/body widths, p5-95 range',np.round([med,motion],2))
assert 2.4<motion[0]<14 and 1.<motion[1]<9.5,'rigid silhouette or excessive sway'
assert 30.<med[2]<44. and 97.<med[3]<120. and 122.<med[4]<152.,'shoulders or head out of proportion'
assert np.max(np.abs(np.diff(x[:,0])))<3.,'jump in stance'
