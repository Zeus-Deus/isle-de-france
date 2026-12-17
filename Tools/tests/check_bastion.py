"""One seam at a time: verify the two radiometrically distinct basalt
regions survive the UE mesh and shader rebuild at the saved camera.
"""
from pathlib import Path
import sys,numpy as np,json,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)];assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr'] and m['rt_lumen_active'] and n['rt_lumen_active']
tr=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert tr[0][k]==tr[1][k],k
a,b=[scene(d)[0]@np.float32([.213,.715,.072]) for d in (p,q)];ratio=np.log2(np.maximum(5,b)/np.maximum(5,a));z=ratio[250:374,775:1013];unchanged=ratio[60:122,877:1140];control=ratio[450:597,12:227]
print('West clefts and ridges in EV; sky and tree control',np.percentile(z,[10,20,50,80,90]).round(3),np.round([np.median(abs(unchanged)),np.median(abs(control))],3))
assert np.mean(z<-.42)>.146 and np.mean(z>.39)>.064 and np.median(z)>-.72,'an overall tint rather than new facet relief'
assert np.median(abs(unchanged))<.026 and np.median(abs(control))<.24,'ambient shift'
