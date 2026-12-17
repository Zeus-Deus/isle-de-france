"""Both height and beam response must be present in the real running world.
Test admission and late settling from the native master independently of the
physically separate verification of wave height, colour and walk cadence.
"""
from pathlib import Path
import sys,csv,numpy as np,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());legs=list(csv.DictReader((p/'footing.csv').open()));r=list(csv.DictReader((p/'route.csv').open()))
assert m['frames']==len(r) and len(legs)==len(r)*2 and m['route'] in ('wade','emerge','ramble','guide')
assert m['live_waves'] and m['step_light'] and m['immersed'] and m['wicking'] and m['bore'] and m['crossflow'] and m['focus_light']
assert m['wave_uploads']>60 and m['wave_ticks']>220 and m['wave_clamps']==0 and .3<m['wave_peak_cm']<6.45
wet=np.array([max(float(l['surface'])-float(l['z']),0.) for l in legs]);h=np.array([float(l['damp'])for l in legs]);
print('Surface max in cm, writes, solver ticks; immersion and remaining wet height p95 cm',m['wave_peak_cm'],m['wave_uploads'],m['wave_ticks'],np.round(np.percentile(wet,95),3),np.round(np.percentile(h-wet,95),3));assert h.max()>3 and wet.max()>3 and (h-wet).max()>2
assert np.min(h-wet)>-.01 and np.isfinite(wet).all() and np.isfinite(h).all()
