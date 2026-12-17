"""Identify the actual rendered species, not a guess about a silhouette.
Diagnostic-only hide tests exclude one foliage layer without moving its bole.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q,r=map(Path,sys.argv[1:]);m,n,v=[json.loads((x/'take.json').read_text())for x in(p,q,r)]
assert m['w']==n['w']==v['w']==1920 and m['route']==n['route']==v['route']
assert [x.get('omit_crown',-1) for x in (m,n,v)]==[0,1,2],'no foliage isolate views'
assert m['instances']==n['instances']==v['instances']
rows=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q,r)]
for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert len({x[k]for x in rows})==1
baseline,filao,palm=[cv2.imread(str(path/'view_00000.png')).astype('f')for path in(p,q,r)]
witness=[]
for off in (filao,palm):
 mask=(abs(baseline-off).mean(2)>32)[:540];witness.append([mask.mean(),*map(np.mean,np.split(mask,4,axis=1))])
print(m['route'],'Filao v palm change (top half, 4 quadrants)',np.round(witness,4));assert np.max(witness)>.008,'neither species visible'
