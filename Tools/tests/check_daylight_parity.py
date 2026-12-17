"""Compare actual downwelling sky radiance, not exposure-compensated display RGB.
The foreland can change metering. Log display change separately, and do not
reinterpret or waive an earlier failed SDR comparison.
"""
from pathlib import Path
import sys, json, csv, cv2, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=(json.loads((x/'take.json').read_text()) for x in (p,q))
r,s=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert m['w']==n['w']==1920 and m['h']==n['h']==1080 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr']
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split(): assert r[k]==s[k], (k,r[k],s[k])
for j in (m,n):assert j['live_sky']==1 and j['rt_lumen_active']
box=np.s_[21:131,600:1500,:3];a,b=[scene(d)[0][box].astype('f') for d in (p,q)]
# The full window includes moving dark palm fronds along the left and
# right edges. Define open sky on the original control alone. Leave a
# three-pixel guard at foliage boundaries; never adapt a mask to the result.
open_air=(a[:,:,2]>2*a[:,:,0])&(a[:,:,0]>600)
open_air=cv2.erode(open_air.astype('uint8'),np.ones((7,7),np.uint8)).astype(bool)
assert open_air.mean()>.55,'insufficient direct sky in the reference'
z=np.abs(np.log2(np.maximum(1.,a)/np.maximum(1.,b)))
t=np.percentile(z[open_air],[50,95],axis=0)
x,y=[cv2.imread(str(d/'view_00000.png'))[box].astype('f')for d in(p,q)]
print('Unmasked with foliage p95 stops',np.percentile(z,95,axis=(0,1)).round(4),'SDR median absolute code change',np.median(abs(x-y)))
print('Sky coverage, median / p95 absolute stops by channel (linear)',round(open_air.mean(),4),np.round(t,4))
assert np.max(t[0])<.009 and np.max(t[1])<.028 and np.min(np.median(b,(0,1)))>600,'changed lighting of sky itself'
