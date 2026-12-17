"""Capture admission for matched OFF runs. Keep normal live/ON admission
strict: an intentionally missing Lumen pass must never count as a hero frame.
"""
from pathlib import Path
import sys,json,subprocess,csv
import numpy as np,cv2
p=Path(sys.argv[1]);q=Path(__file__).parent
m=json.loads((p/'take.json').read_text());assert (p.parent/(p.name+'.rc')).read_text().strip()=='0'
assert m['engine'].startswith('5.9.') and m['map'].endswith('WestShore') and m['pending']==0 and m['frames']==1
assert m['packaged']==1 and m['global_illumination']==0 and not m['gi_active'] and not m['rt_lumen_active'] and m['working_hdr']
assert m['body'] and m['ray_tracing'] and m['surface_shadows']==1 and m['instances']>5000 and m['reflection']==1
for check,arg in [('shaders',p.parent/(p.name+'.log')),('linear',p),('clock',p),('steps',p),('vram',p)]:
    subprocess.run([sys.executable,'-I',str(q/('check_'+check+'.py')),str(arg)],check=True)
row=next(csv.DictReader((p/'route.csv').open()));im=cv2.imread(str(p/'view_00000.png'));assert im.shape==(1080,1920,3) and np.std(im)>16 and row['gi']=='0' and row['pending']=='0'
print('Packaged native GI-off comparison only, scene-linear and displayed views:',p.name)
