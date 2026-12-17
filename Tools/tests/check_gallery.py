"""Visual acceptance needs held-out angles as well as an integrated walk and hero views."""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
samples=[];required={'walk','back','feet','water','reverse','sun','shade','line','coral','floor','south','north'};seen=set()
for arg in sys.argv[1:]:
    p=Path(arg);j=json.loads((p/'take.json').read_text());pose=next(csv.DictReader((p/'route.csv').open()));name=j['route'];assert name not in seen;seen.add(name)
    im=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR);h,w=im.shape[:2];assert (w,h)==(j['w'],j['h']) and w>=1600
    y=im@np.array([.072,.715,.213],dtype='f');pcts=np.percentile(y,[.01,1,50,99,99.99]);dark=float((y<4).mean());bright=float((y>251).mean())
    print(name, np.round(pcts,1),round(dark,4),round(bright,4));assert .0<=dark<.065 and .0<=bright<.024
    assert j['working_hdr'] and j['gi_active'] and j['rt_lumen_active'] and not j['scene_capture'] and j['body']
    assert j['instances']>5000 and j['pending']==0 and pose['pending']=='0' and float(pose['height'])==159
    samples.append({'view':name,'file':name+'.png','width':w,'height':h,'game_build':j['engine'],'packaged':bool(j['packaged']),'camera_cm':{k:float(pose[k]) for k in ('eyex','eyey','eyez')},'camera_deg':{k:float(pose[k]) for k in ('yaw','pitch','roll')},'sun_deg':float(pose['sun']),'world_seconds':float(pose['world']),'horizontal_fov':88,'shadow_lt4':dark,'bright_gt251':bright})
assert not required-seen,required-seen
assert len(set(tuple(r['camera_deg'].values()) for r in samples))==len(samples)
print('All',len(samples),'key, field-detail and outlying views present')
(Path(sys.argv[1]).parent/(Path(sys.argv[1]).name+'-views.json')).write_text(json.dumps(samples,indent=2))
