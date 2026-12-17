"""At human eye height the mountain needs separation by air, not a
high-detail speckled wall pasted into the grove. Keep the wide ledges clear
and detail in the deep seams. Compare only matched default walking views.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
cv2.setNumThreads(1)

def sample(view):
 m=json.loads((view/'take.json').read_text());r=next(csv.DictReader((view/'route.csv').open()))
 assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k]for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky'.split()]+[r[k]for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 rgb=cv2.imread(str(view/'view_00000.png'))[:,:,::-1].astype('f');y=rgb@np.float32([.213,.715,.072]);rock=y[230:423,900:1133]
 mid=cv2.GaussianBlur(rock,(0,0),1.25);fine=rock-mid;faces=mid-cv2.GaussianBlur(rock,(0,0),8.)
 stats=np.r_[np.mean(abs(fine)>44.),np.mean(rock<52.),np.std(fine),np.std(faces),np.mean(rock>184.),np.percentile(y[690:970,241:573],70),np.median(y[36:127,886:1180]),np.mean(y[270:359,823:840]<35)]
 print(view.name,'point contrast, core shade, fine, ledges, lit, beach, sky, gully',stats.round(5));return stats,fix

(a,u),(b,v)=map(sample,map(Path,sys.argv[1:]));assert u==v
assert b[0]<a[0]*.91 and b[1]<a[1]*.865 and b[7]<.025, 'busy stone or blocked clefts'
assert a[2]*.86<b[2]<a[2]*.988 and a[3]*.9<b[3]<a[3]*1.04 and .014<b[4]<.064,'over-softened or high-frequency glitter'
assert abs(a[5]-b[5])<3.8 and abs(a[6]-b[6])<3.8, 'changed the whole image'
