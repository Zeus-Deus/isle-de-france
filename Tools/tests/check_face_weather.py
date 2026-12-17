"""Metered sky, rising from an initially cool basalt wall to last light.
Check the exact rehearsal in real time, not an interpolation of stills."""
from pathlib import Path
import sys,json,cv2,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='sundial' and m['live_sky']==1 and m['working_hdr'] and m['rt_lumen_active']
assert m['frames']==len(r) and len(r)>155
series=[]
for i in range(len(r)):
 c=cv2.imread(str(p/f'view_{i:05d}.png'))[:,:,::-1].astype('f');h,w=c.shape[:2];c=c[round(.222*h):round(.416*h),round(.474*w):round(.546*w)];y=c@np.float32([.213,.715,.072]);shade=c[y<np.percentile(y,19)];light=c[y>np.percentile(y,81)];series.append([*np.median(light,0),*np.median(shade,0),(y<8).mean()])
s=np.array(series);gap=s[:,0]-s[:,2];print('Cliff display key & shadow start/middle/end',s[[0,len(s)//2,-1]].round(2),'peak red-blue gain and per-frame p99',np.ptp(gap),np.percentile(abs(np.diff(s[:,:3],axis=0)),99));assert np.ptp(gap)>17 and s[:,6].max()<.03 and np.percentile(abs(np.diff(s[:,:3],axis=0)),99)<7 and gap.max()>48.
