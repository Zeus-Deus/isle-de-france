"""Keep the angular outlines of the foreground, but carry the forest as
larger, unevenly overlapping masses across the base of the cliff. Compare
registered pixels only; do not treat SDR code values as scene luminance.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
cv2.setNumThreads(1)

def sample(p):
 m=json.loads((p/'take.json').read_text());pose=next(csv.DictReader((p/'route.csv').open()));assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k]for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky sea_mist'.split()]+[pose[k] for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 c=cv2.imread(str(p/'view_00000.png'))[:,:,::-1].astype('f');y=c@np.float32([.213,.715,.072]);out=[]
 for box in (np.s_[479:513,907:1058],np.s_[471:536,684:856],np.s_[441:521,1041:1201]):
  x=y[box];g=cv2.GaussianBlur(x,(0,0),1.25);patch=g-cv2.GaussianBlur(x,(0,0),6.2)
  out.append([np.mean(x<36),np.mean(x>221.),np.mean(x),np.std(patch),np.std(x-g),np.mean(np.abs(x-g)>34.)])
 out=np.array(out);print(p.name,'blocked, blown, Y, stand shading, high frequency, specks',out.round(5));return out,fix,c
(a,x,ca),(b,y,cb)=map(sample,map(Path,sys.argv[1:]));assert x==y
for roi in (np.s_[21:131,600:1500],np.s_[685:900,268:714]):assert np.median(abs(ca[roi]-cb[roi]))<3.
assert np.median(abs(ca[479:513,907:1058]-cb[479:513,907:1058]))>2.,'no change in forest apron'
assert np.min(b[:,2]/a[:,2])>.855 and np.max(b[:,2]/a[:,2])<1.173 and b[:,0].mean()<.079 and b[:,1].mean()<.048,'unbalanced exposure'
assert b[:,4].mean()<.979*a[:,4].mean() and b[:,5].mean()<.94*a[:,5].mean(),'too much local grain'
assert b[:,3].mean()>.78*a[:,3].mean() and b[:,3].mean()/b[:,4].mean()>.98*a[:,3].mean()/a[:,4].mean(),'flat painted forest'
