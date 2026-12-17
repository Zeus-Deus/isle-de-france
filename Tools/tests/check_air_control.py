"""Keep the drying shelf separate from cloud/sky comparison: read actual
exposure-independent sky in adjacent runtime traces to detect a changed globe.
Also assess whether the indirect fill is lost on the scuffed ground.
"""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['rt_lumen_active'] and n['rt_lumen_active']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split():assert r[k]==s[k],k
a,b=[scene(d)[0]for d in(p,q)]
regions=[np.s_[906:1034,410:754],np.s_[945:1000,1040:1080],np.s_[243:396,901:1123],np.s_[55:144,891:1072],np.s_[448:625,7:287]]
ratio=np.array([np.median(b[z],axis=(0,1))/np.median(a[z],axis=(0,1)) for z in regions]);print('Linear ratios: berm / shade / tower / sky / trunk',np.round(ratio,4));assert np.all(abs(ratio[3]-1)<.01),'actual sky changed'
assert np.max(abs(ratio[2]-1))<.037,'actual cliff shifted'
assert np.max(abs(ratio[1]-1))<.15 and np.max(abs(ratio[4]-1))<.116,'lost shaded side'
