"""Fail if authoring returns success but expected walks, instances or transforms are absent."""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);assert (p/'placement.json').exists(),'missing population input'
lib=json.loads((p/'manifest.json').read_text()); meshes={v['name'] for v in lib['meshes']}; f=json.loads((p/'placement.json').read_text())
num=0
for s in f['stands']:
    assert s['mesh'] in meshes,s['mesh']
    z=np.array(s['poses']);num+=len(z)
    assert z.shape[1]==9 and np.isfinite(z).all() and (z[:,6:]>0).all()
    if s['collision']:
        assert min(np.linalg.norm(z[:,:2]-np.array([0,300]),axis=1))>90
assert num>400
print('Placement validated:',num)
