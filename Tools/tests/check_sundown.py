"""Compare a matched clear-sun render with the same late sun behind the
actual cloud deck, using unexposed camera values and no display curves."""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route']=='sundial' and m['w']==n['w']==1344 and m['working_hdr'] and n['working_hdr']
assert m['cloud_light']==0 and n['cloud_light']==1, 'provide a clear-sun and a cloud-shadow take'
a,b=[list(csv.DictReader((x/'route.csv').open()))for x in (p,q)]
assert len(a)==len(b)==189 and all(i[k]==j[k] for i,j in zip(a,b)for k in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin'.split())
lo=[]
for j in [0,65,94,134,159,172,188]:
 x,y=[scene(d,j)[0]@np.array([.213,.715,.072],dtype='f')for d in(p,q)]
 ratio=cv2.GaussianBlur(np.clip((y+1)/(x+1),0,1.3),(0,0),2.3);v=ratio[166:296,624:799];beach=ratio[615:724,340:826];s=[np.mean(v<.72),np.mean(v>.93),np.mean(v[78:]<.72),np.mean(v[:45]<.72),np.median(beach)]
 print('Elevation, shaded, lit, lower shade, upper shade, sand ratio',a[j]['sun'],np.round(s,3));lo.append(s)
assert np.min(np.array(lo)[:,4])>.92,'beach eclipsed by low cloud deck'
assert np.mean(np.array(lo)[-3:,0])>.105 and .09<lo[-1][0]<.52 and lo[-1][1]>.33,'last-light separation lost'
assert lo[-1][2]>lo[-1][3]+.025,'highest buttress should still catch the setting sun'
