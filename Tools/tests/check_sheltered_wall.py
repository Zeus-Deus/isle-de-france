"""A low key should illuminate broken shelves, not wash amber into the
whole west wall. Verify the same pose and source first. A darker or cooler
sky, a lowered exposure or a uniform reduction in saturation is not a fix.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
cv2.setNumThreads(1)

def sample(p):
 m=json.loads((p/'take.json').read_text()); r=next(csv.DictReader((p/'route.csv').open()))
 assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k]for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky sea_mist'.split()]+[r[k]for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 allrgb=cv2.imread(str(p/'view_00000.png'))[:,:,::-1].astype('f');box=np.s_[230:423,900:1133];rgb=allrgb[box];a,meta=scene(p);lum=a[box]@np.float32([.213,.715,.072]);y=rgb@np.float32([.213,.715,.072]);red=rgb[:,:,0]-rgb[:,:,2];area=cv2.GaussianBlur(y,(0,0),8.56)
 warm=(red>29)&(y<149)&(y>60);edges=(red>40)&(y>149);pad=(y>111)&(abs(y-area)<18)&(red>31)
 table=np.r_[warm.mean(),edges.mean(),pad.mean(),np.percentile(lum,80)/np.percentile(lum,20),np.percentile(y,[5,50,95]),np.mean(y<34),np.median(allrgb[685:900,268:714]),np.median(allrgb[34:123,860:1196]),meta['pre_exposure']]
 print(p.name,'warm midtones, bright ribs, warm flats, linear contrast, 5/50/95, lost, shore, sky, exposure',table.round(6));return table,fix
(a,k),(b,l)=map(sample,map(Path,sys.argv[1:]));assert k==l
assert b[0]<a[0]*.87 and b[2]<a[2]*.86,'amber still washes over recesses'
assert a[1]*.70<b[1]<a[1]*1.18 and b[6]>a[6]-10 and b[3]>a[3]*.98,'lost the lit steps'
assert b[4]>46 and 88<b[5]<111 and b[7]<.012,'murky or blocked'
assert max(abs(b[8:10]-a[8:10]))<4 and abs(np.log2(b[10]/a[10]))<.055,'not a matched sky or light level'
