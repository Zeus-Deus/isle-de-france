"""Compare a fixed calm, middle-depth and disturbed surface region. Narrow
bright folds should return to the near pool, without whitening the quiet gaps
or erasing the bottom in the band of glints offshore. Use matched views.
"""
from pathlib import Path
import sys,json,csv,cv2,numpy as np
cv2.setNumThreads(1)

def sample(p):
 m=json.loads((p/'take.json').read_text());pose=next(csv.DictReader((p/'route.csv').open()))
 assert m['w']==1920 and m['h']==1080 and m['route']=='water' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k] for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky sea_mist'.split()]+[pose[k] for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 c=cv2.imread(str(p/'view_00000.png'))[:,:,::-1].astype('f');y=c@np.float32([.213,.715,.072]);out=[]
 for box in (np.s_[328:618,663:1241],np.s_[612:915,902:1636],np.s_[370:646,1256:1728]):
  region=y[box];lo=cv2.GaussianBlur(region,(0,0),12.8);hi=cv2.GaussianBlur(region,(0,0),1.04)-lo
  peak=hi>22.;dist=cv2.distanceTransform(peak.astype(np.uint8),cv2.DIST_L2,5)
  sharp=region-cv2.GaussianBlur(region,(0,0),1.6)
  out.append([peak.mean(),np.mean(dist[peak]),np.percentile(hi,98),np.percentile(sharp,99),np.mean(hi>53.),np.mean(region>233.),np.median(region),np.std(lo)])
 z=np.array(out);print(p.name,'coverage, thickness, folds, fine, flare, saturation, median, bed',z.round(4));return z,fix
(a,j),(b,k)=map(sample,map(Path,sys.argv[1:]));assert j==k
assert b[1,3]>1.105*a[1,3] and b[1,2]>1.035*a[1,2],'quiet ankle pool still diffuse'
assert np.max(b[:,1]/a[:,1])<1.064 and np.mean(b[:,3]/b[:,1])>1.045*np.mean(a[:,3]/a[:,1]),'broadened the whole footprint'
assert np.max(b[:,5])<.009 and np.max(b[:,4])<.015 and np.max(abs(a[:,6]-b[:,6]))<4.,'flare or loss of tonality'
assert np.min(b[:,7]/a[:,7])>.87 and np.min(b[:,0]/a[:,0])>.72 and np.max(b[:,0]/a[:,0])<1.31,'lost the bottom or covered it in white'
