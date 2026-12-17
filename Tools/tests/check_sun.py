"""Measure changing sunlight at the same camera. Compare a warm crest and shaded foliage."""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='sundial','missing sun test'
angles=np.array([float(i['sun']) for i in r]); assert np.ptp(angles)>7 and angles.min()>=2.1 and angles.max()<=18
assert len(set((x['x'],x['y'],x['yaw']) for x in r))==1 and all(x['gi']=='1' for x in r)
cols=[]
for j in (np.argmin(angles),np.argmax(angles)):
    rgb,_=scene(p,j);h,w=rgb.shape[:2];roi=rgb[int(.24*h):int(.44*h),int(.444*w):int(.565*w)];cols.append(roi.reshape(-1,3).mean(0));print('angle',angles[j],'mean scene linear rock region RGB',cols[-1])
assert cols[0][0]/cols[0][2]>1.05*cols[1][0]/cols[1][2], 'face did not warm as sun lowered'
assert cols[0][0]<cols[1][0], 'late sun did not attenuate'
