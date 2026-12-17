"""Warm capture: visible indirect light in the shaded grove must be
stable between independent launches. Equal flags alone do not prove this.
"""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
energies=[];first=None
for key in sys.argv[1:]:
 p=Path(key);m=json.loads((p/'take.json').read_text());assert m['w']==1920 and m['route']=='back' and m['rt_lumen_active'] and m['gi_active'] and m['working_hdr']
 r=next(csv.DictReader((p/'route.csv').open()));state=[r[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split()]
 if first is None:first=state
 else:assert state==first
 v,info=scene(p);regions=[np.s_[906:1034,410:754],np.s_[945:1000,1040:1080],np.s_[243:396,901:1123],np.s_[55:144,891:1072],np.s_[448:625,7:287]]
 rgb=np.array([np.median(v[z],axis=(0,1)) for z in regions]);print(p.name,round(-np.log2(info['pre_exposure']),3),np.round(rgb[-1],1));energies.append(rgb)
a=np.array(energies);diff=np.log2(a.max(0)/a.min(0));print('Max linear delta (EV), sand / shadow / crest / sky / trunk',np.round(diff.max(axis=1),3))
assert len(a)>=3 and diff.max()<.115 and np.min(a[:,4,1])>240 and np.max(a[:,4,1])<560,'inconsistent sky fill or mismatched exposure-independent light'
