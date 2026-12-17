"""Admit an independent density control. Changes must be in the local bed,
not the reflective peak or a white overlay. Same instant, sun and exposure
inputs; compare the radiance before the engine's adaptive film curve.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='water' and m['working_hdr'] and n['working_hdr'] and m['rt_lumen_active'] and n['rt_lumen_active']
assert m.get('focus_light')==1 and n.get('focus_light')==0,'missing isolated bed control'
r,s=[next(csv.DictReader((d/'route.csv').open())) for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split(): assert r[k]==s[k],k
a,b=[scene(x)[0]@np.array([.213,.715,.072],'f')for x in (p,q)];dl=np.log2(np.maximum(1.,a)/np.maximum(1.,b));panel=dl[270:750,620:1560];print('EV delta p2/10/50/90/98 in clear bed, bright control and glint count',np.round(np.percentile(panel,[2,10,50,90,98]),3),np.median(abs(dl[b>50000.])),np.sum(b>50000.));assert np.percentile(panel,98)>.15 and np.ptp(np.percentile(panel,[10,90]))>.145 and abs(np.median(panel))<.32,'no caustic folds in light field'
assert np.sum(b>50000.)>350 and np.median(abs(dl[b>50000.]))<.16,'unrelated gain affects reflections'
