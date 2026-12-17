"""A quieter, darker face without crushing shadows or removing its sunlit ledges.
Measured at the same exposure regime from two real eye renders, before lens as well as after.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
cv2.setNumThreads(1)

def sample(p):
 m=json.loads((p/'take.json').read_text());pose=next(csv.DictReader((p/'route.csv').open()))
 assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['working_hdr'] and m['rt_lumen_active']
 fix=[m[k]for k in 'w h route screen study hit_mode postprocess_gi reflect_bounces live_sky sea_mist'.split()]+[pose[k] for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 a,meta=scene(p);lum=a@np.float32([.213,.715,.072]);c=cv2.imread(str(p/'view_00000.png'))[:,:,::-1].astype('f');y=c@np.float32([.213,.715,.072]);out=[]
 # Central west face, sheltered side, wider mass. Ground and sky are controls.
 for box in (np.s_[230:423,900:1133],np.s_[266:404,802:965],np.s_[266:400,693:1157]):
  x=y[box];b=lum[box];gold=(c[box][...,0]-c[box][...,2]>36)&(x>149.)
  g=cv2.GaussianBlur(x,(0,0),1.25);patch=g-cv2.GaussianBlur(x,(0,0),7.8)
  out.append([np.mean(x<96), np.mean(gold),np.percentile(b,80)/np.percentile(b,20),np.median(b),np.percentile(b,95),np.percentile(x,5),np.mean(x<32),np.std(patch),np.mean(abs(x-g)>44.)])
 out=np.array(out);print(p.name,'shade, gold, p80/20, median, p95, darkest 5%, black, local SD, sparkle',out.round(5));return out,fix,meta['pre_exposure'],c
(a,x,ea,ca),(b,y,eb,cb)=map(sample,map(Path,sys.argv[1:]));assert x==y and abs(np.log2(eb/ea))<.055
for roi in (np.s_[21:131,600:1500],np.s_[685:900,268:714]):assert np.median(abs(ca[roi]-cb[roi]))<3.
assert b[0,0]>a[0,0]+.033 and b[2,0]>a[2,0]+.02 and b[0,3]<a[0,3]*.94,'the large faces are still midtone'
assert np.min(b[:,2]/a[:,2])>1.035 and np.min(b[:,7]/a[:,7])>1.0,'lost separation on projected shelves'
assert np.min(b[:,1]/a[:,1])>.83 and np.min(b[:,4]/a[:,4])>.935 and b[0,1]>.11,'lost warm sunlit ledges'
assert np.min(b[:,5])>42 and np.max(b[:,6])<.014 and b[0,8]<.016,'black fill or sparkle'
