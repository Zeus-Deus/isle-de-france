"""Changing only output resolution must not shift the apparent water depth.
Compare ray-traced, photo-linear footage after bringing it to a common scale.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);s=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert all(t['route']=='water' and t['working_hdr'] and t['screen']==100 for t in s) and [t['w'] for t in s]==[1344,1920]
a,b=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'):assert a[k]==b[k]
def field(src):
 rgb=cv2.resize(scene(src)[0],(336,189),interpolation=cv2.INTER_AREA)[68:169,135:296]
 # Log-average, keeping the sun from swamping transmitted bottom detail.
 return cv2.GaussianBlur(np.log2(np.maximum(10.,rgb)),(0,0),3.7)
x,y=map(field,(p,q));err=np.abs(x-y);print('Resolution-dependent stop errors p50/90/97 and avg',np.round([*np.percentile(err,[50,90,97]),err.mean()],4));assert np.percentile(err,90)<.14 and err.mean()<.064,'refraction offset scales with window resolution'
