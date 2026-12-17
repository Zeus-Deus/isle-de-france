"""A/B on the admitted linear game viewport. Control the OFF transition by
the project key path or r.DynamicGlobalIlluminationMethod, not the editor.
A sky patch and dark vegetation patch are anchored to the frozen reverse
walk pose. Verify a genuine gain in indirect light without changing sunlight.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route'] and m['route'] in ('reverse','back','roots','shade')
assert m['working_hdr'] and n['working_hdr'] and m['gi_active']==1 and m['rt_lumen_active']==1 and n['gi_active']==0
assert m['surface_shadows']==n['surface_shadows']==1 and m['stands']==n['stands'] and m['instances']==n['instances']
for key in ('film_toe','local_shadow','sea_mist','screen','postprocess_reflections','warm'):assert m[key]==n[key],key
r,s=[next(csv.DictReader((x/'route.csv').open()))for x in(p,q)]
for key in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin sky_scale'.split(): assert r[key]==s[key],key
rgb=np.float32([.212639,.715169,.072192]);a,b=[scene(x)[0]@rgb for x in(p,q)]
assert np.isfinite(a).all() and np.isfinite(b).all()
# Select two broad ranges from the OFF field alone, never the delta.
low,high=np.percentile(b[570:],[8,37]);mask=(b[570:]>max(3.,low))&(b[570:]<high)
x,y=a[570:][mask],b[570:][mask];delta=x-y;stops=np.log2(np.maximum(1.,x)/y)
print('Controls: same solar, clocks, lens, film and geometry.',m['route'],'samples',mask.sum(),'Y on/off; Y difference p10/50/90; median EV and fraction lifted',np.round([np.median(x),np.median(y),*np.percentile(delta,[10,50,90]),np.median(stops),np.mean(delta>0.)],4))
assert mask.sum()>120000 and np.median(delta)>20 and np.median(stops)>.065 and np.mean(delta>0.)>.68,'no coherent lift in dark lower field'
