"""Measure advection against a separately rendered no-sea plate at the same clock,
not hue in the sun glint: the foam/sand boundary is not the turquoise depth boundary."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);s=json.loads((p/'take.json').read_text());m=json.loads((q/'take.json').read_text());assert s['route']==m['route']=='wash' and s['frames']==m['frames'] and s['frames']>=4*s['rate']
h,w=s['h'],s['w'];fields=[];strip=[]
for j in range(s['frames']):
    a,b=[cv2.imread(str(k/f'view_{j:05d}.png')).astype('f') for k in (p,q)]
    # Account for the whole-screen exposure response in the above-water control.
    water=(a-b);u=water[:,int(.715*w):int(.779*w)].mean(1);fields.append(u-u[-12:].mean(0));strip.append(a[:,int(.43*w):int(.48*w)].mean((1,2)))
response=np.array(fields);y=np.mean(abs(response),axis=2);smooth=cv2.GaussianBlur(y,(1,15),0)
near=np.arange(h)[None,:];front=np.where(smooth>24.,near,-1).max(1);span=np.ptp(np.percentile(front,[5,95]));glints=np.array(strip)
print('Wash response across actual sand: edge pixel percentiles',np.percentile(front,[5,50,95]),'retreat (px)',span,'sunpath p95',np.percentile(glints,95))
assert span>.16*h and np.median(front)>.32*h and (front!=-1).mean()>.93,'shoreline does not advance and retreat'
assert np.percentile(glints,95)>202 and np.std(glints[:,int(h*.57)])>4,'no flash of reflected light on wet edge'
