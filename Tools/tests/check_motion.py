"""Fixed view on the small wave trains. Measure motion in world-anchored highlights,
not changes in the actor, horizon or sun disc. Compare against identical controller/pose.
"""
from pathlib import Path
import csv,sys,numpy as np,cv2,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='water' and m['frames']>72,'missing animated shallows probe'
assert len(set((x['x'],x['y'],x['yaw'],x['sun']) for x in r))==1 and all(x['pending']=='0' for x in r)
imgs=[]
for j in range(len(r)):
    a=cv2.imread(str(p/f'view_{j:05d}.png'));h,w=a.shape[:2];im=a[int(.65*h):int(.93*h),int(.365*w):int(.83*w)].astype('f')
    y=im@np.array([.072,.715,.213],dtype='f');imgs.append(cv2.resize(y,(236,88),interpolation=cv2.INTER_AREA))
stack=np.stack(imgs);d=np.std(stack,axis=0);high=stack-np.stack([cv2.GaussianBlur(k,(0,0),4.5) for k in stack]);
print('Temporal sigma P10,50,90; spatial high-band RMS; frame deltas P05,50,95',np.round(np.percentile(d,[10,50,90]),2),np.round(high.std(),2),np.round(np.percentile(np.abs(np.diff(high,axis=0)).mean((1,2)),[5,50,95]),2))
assert np.median(d)>3 and np.percentile(d,90)>6 and high.std()>3
assert np.min(np.abs(np.diff(high,axis=0)).mean((1,2)))>.4
