"""The real player can toggle full ray-hit lighting while moving. This is
not G: diffuse GI must stay on. Exercise the same keyboard handling and read
back camera settings *after* Unreal has blended all volumes for each draw.
"""
from pathlib import Path
import sys,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert 'lighting' in r[0] and m['route']=='relight','no interactive lighting profile'
assert m['frames']==len(r) and len(r)>95 and m['working_hdr'] and m['rt_lumen_active']
assert all(x['driver']=='input' and x['gi']=='1' for x in r)
mode=np.array([int(x['lighting']) for x in r]);changes=np.flatnonzero(np.diff(mode))+1;key=np.flatnonzero([i['key']=='L' for i in r]);print('Lighting key, resolved view change, levels',key,changes,np.unique(mode))
assert len(key)==len(changes)==2 and np.all(abs(changes-key)<=1) and set(mode)=={1,2} and mode[0]==mode[-1]
assert np.ptp([float(i['x'])for i in r])>80 and np.ptp([float(i['yaw'])for i in r])>40
assert all(2.<=float(x['gather'])<6. for x in r) and m['screen_ao']==1
