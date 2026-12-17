"""An oblique camera naturally foreshortens waves. Long parallel dark
lines should break up without losing that projected perspective or the
sun path. Tripod, time, sky profile and projected size held fixed.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
cv2.setNumThreads(1)

def sample(t):
 m=json.loads((t/'take.json').read_text());r=next(csv.DictReader((t/'route.csv').open()))
 assert m['w']==1920 and m['h']==1080 and m['route']=='water' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k]for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky'.split()]+[r[k]for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 rgb=cv2.imread(str(t/'view_00000.png'))[:,:,::-1].astype('f');y=rgb@np.float32([.213,.715,.072]);out=[]
 for region in (y[273:667,690:1659],y[190:490,517:1690],y[450:900,665:1811],y[310:798,312:1510]):
  hi=cv2.GaussianBlur(region,(0,0),1.24)-cv2.GaussianBlur(region,(0,0),10.);a,b=np.gradient(hi);j=np.hypot(a,b);q=np.average(np.exp(2j*np.arctan2(a,b)),weights=np.minimum(11.,j));c=(hi-np.mean(hi))/hi.std();auto=np.mean([np.mean(c[:,:-k]*c[:,k:])for k in range(10,36,3)])
  out.append([hi.std(),abs(q),np.degrees(np.angle(q))/2,auto,hi.mean(1).std()/hi.std(),np.mean(region>240),np.mean(region)])
 print(t.name,'RMS, directional bias, angle, coherence, line weight, clipping, mean',np.round(out,4));return np.array(out),fix

(a,u),(b,v)=map(sample,map(Path,sys.argv[1:]));assert u==v
assert np.mean(b[:,1])<.933*np.mean(a[:,1]) and np.mean(b[:,3])<.89*np.mean(a[:,3]),'long, parallel wave bands remain'
assert np.min(b[:,1])>.235 and np.min(b[:,2])>54 and np.max(b[:,4])<.158,'flat noise or sheet wake'
assert np.all((b[:,0]/a[:,0]>.86)&(b[:,0]/a[:,0]<1.21)) and np.max(b[:,5])<.012 and np.min(b[:,6]/a[:,6])>.89,'dull, too sharp, clipped or darkened'
