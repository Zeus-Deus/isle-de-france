"""Check real source-pixel regions across the stationary rear view at the same sun. Track unresolved facets and grays, not global ambient colour."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
cv2.setNumThreads(1)

def take(p):
 m=json.loads((p/'take.json').read_text());r=next(csv.DictReader((p/'route.csv').open()));assert m['map']=='WestShore' and m['w']==1920 and m['h']==1080 and m['route']=='back' and m['rt_lumen_active']
 fix=[m[k]for k in 'screen study hit_mode postprocess_gi reflect_bounces live_sky sea_mist'.split()]+[r[k]for k in 'world eyex eyey eyez yaw pitch roll sun sun_lux sun_kelvin sky_scale'.split()]
 a=scene(p)[0];l=a@np.float32([.213,.715,.072]);x=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR).astype('f')@np.float32([.072,.715,.213]);res=[]
 for y0,y1,x0,x1 in ((230,423,900,1133),(266,404,802,965),(318,457,1175,1319)):
  b=x[y0:y1,x0:x1];c=l[y0:y1,x0:x1];mid=cv2.GaussianBlur(b,(0,0),1.25);f=b-mid;layer=mid-cv2.GaussianBlur(b,(0,0),9.2)
  res.append([np.mean(abs(f)>44.),f.std(),layer.std(),np.percentile(c,90),np.percentile(c,25),np.percentile(c,85)/np.percentile(c,20)])
 z=np.array(res);print(p.name,'sparkles, fine, relief, lit, shade, dynamic range',z.round(5));return z,fix
(a,k),(b,h)=map(take,map(Path,sys.argv[1:]));assert k==h
assert b[0,0]<.916*a[0,0] and b[0,1]<a[0,1]*.984, 'too much high-frequency sparkle on exposed face'
assert np.min(b[:,2]/a[:,2])>.855 and np.min(b[:,3]/a[:,3])>.82, 'silenced the western ribs'
assert np.min(b[:,4]/a[:,4])>.89 and np.min(b[:,5]/a[:,5])>.82, 'lost detail or haze flattened the view'
