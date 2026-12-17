"""Verify native half-float scene colour before tone mapping, including metadata."""
from pathlib import Path
import numpy as np,json,sys
p=Path(sys.argv[1]);fs=sorted(p.glob('linear_*.rgba16f'))
assert fs,'missing pre-tonemap game framebuffer'
j=json.loads((p/'take.json').read_text()); info=[json.loads(i) for i in (p/'linear.jsonl').read_text().splitlines()]
assert len(fs)==j['frames']==len(info)
for i in range(len(fs)):
    m=info[i]; assert i==m['frame'] and fs[i].name==f'linear_{i:05d}.rgba16f'
    assert m['w']==j['w'] and m['h']==j['h'] and m['pre_exposure']>0
    a=np.fromfile(fs[i],'<f2').reshape(j['h'],j['w'],4)[:,:,:3].astype('f')
    assert np.isfinite(a).all() and np.mean(a)>.0001
    if i==0:print('raw',a.min(),a.max(),m,'radiance range',np.percentile(a/m['pre_exposure'],[0,10,50,90,99,100]))
    if i==0 and j['route']=='sun': assert np.max(a)>2.0 and np.percentile(a,99.999)/np.median(a)>12
print('Passed native pre-tone-map data',len(fs))
