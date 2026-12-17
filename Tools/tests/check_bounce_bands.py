"""Reference reading over a fixed lower field. Verify shading contribution
in stops and its distribution; do not treat boost in an entire frame as GI.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route'] and m['route'] in ('reverse','back','roots','shade','feet','custom','basalt')
assert m['working_hdr'] and n['working_hdr'] and m['gi_active']==1 and m['rt_lumen_active']==1 and n['gi_active']==0
assert m['stands']==n['stands'] and m['instances']==n['instances']
for key in ('film_toe','local_shadow','sea_mist','screen','postprocess_reflections','warm','indirect','final_gather'):assert m[key]==n[key],key
r,s=[next(csv.DictReader((x/'route.csv').open()))for x in(p,q)]
for key in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin sky_scale'.split(): assert r[key]==s[key],key
rgb=np.float32([.212639,.715169,.072192]);a,b=[scene(x)[0]@rgb for x in(p,q)]
assert np.isfinite(a).all() and np.isfinite(b).all()
traces=[]
for band in [(0,10),(10,30),(30,70),(70,90)]:
    low,high=np.percentile(b[570:],band);mask=(b[570:]>max(3.,low))&(b[570:]<high)
    x,y=a[570:][mask],b[570:][mask];delta=x-y;stops=np.log2(np.maximum(1.,x)/y)
    arr=dict(band=band,samples=int(mask.sum()),median_on=float(np.median(x)),median_off=float(np.median(y)),median_ev=float(np.median(stops)),p_abs_90_ev=float(np.percentile(abs(stops),90)),above=float(np.mean(delta>0.)),witness=float(np.mean(abs(stops)>.10)))
    print(m['route'],band,'n, delta EV, |EV| P90, fraction with |EV| > .10:',arr['samples'],np.round([arr['median_ev'],arr['p_abs_90_ev'],arr['witness']],4));traces.append(arr)
assert all(x['samples']>55555 for x in traces) and max(x['p_abs_90_ev'] for x in traces)>.13 and max(x['witness']for x in traces)>.144,'no distinct GI signal'
if not (p/'gi-comparison.json').exists():(p/'gi-comparison.json').write_text(json.dumps({'off_take':q.name,'on_take':p.name,'bands':traces},indent=2))
