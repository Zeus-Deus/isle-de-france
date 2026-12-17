"""Stationary maximum GI study. Compare final *resolved* PP settings and
same-eye, same-world samples to the full-hit walking profile. Both profiles
use real ray generation and real time, not neural image enhancement.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert n.get('hit_mode')==m.get('hit_mode')==1 and n['rt_lumen_active'] and m['rt_lumen_active'],'missing hit modes'
assert n['final_gather']>=6 and m['final_gather']==2 and n['scene_quality']>=2 and n['reflect_quality']>=2 and n['reflect_bounces']>=2
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin sky_scale'.split():assert r[k]==s[k]
a,b=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f') for path in(p,q)]
d=abs(a-b);print('full-hit study, mean/P90/P99 abs display difference',np.round([d.mean(),*np.percentile(d,[90,99])],4))
assert .14<d.mean()<6. and np.percentile(d,99)<30. and np.mean(b<5.)<.012,'profile ineffective or broken'
