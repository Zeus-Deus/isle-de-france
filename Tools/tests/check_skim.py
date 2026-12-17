"""Prove improved crest shape in the actual game. Compare matched frames, no
artificial motion blur, cropping of the horizon or normalization of foam albedo."""
from pathlib import Path
import sys,cv2,json,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='wash' and m.get('bore')==1,'no enhanced surf test'
colors=[];high=[]
for j in range(m['frames']):
 rgb=cv2.imread(str(p/f'view_{j:05d}.png'))[:,:,::-1];h,w=rgb.shape[:2];roi=rgb[int(.21*h):int(.84*h),int(.63*w):int(.94*w)].astype('f')
 delta=roi[:,:,1]-roi[:,:,0];bright=roi.min(2);high.append(np.mean((bright>182)&(abs(delta)<18)))
 colors.append([np.percentile(delta,75),np.std(roi[:,:,1]-cv2.GaussianBlur(roi[:,:,1],(0,0),sigmaX=7.))])
colors=np.array(colors);print('Breaking foam and underlying surface, p5 p50 p95',np.percentile(high,[5,50,95]).round(4),np.percentile(colors,[5,50,95],axis=0).round(2))
assert m['frames']>=4*m['rate'] and np.std(high)>.002 and np.max(high)>.018 and np.percentile(high,90)<.58
assert np.median(colors[:,1])>3 and np.ptp(colors[:,0])>5
