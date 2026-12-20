"""Validate the authored Dry Garden mesh bundle without opening Unreal."""
from pathlib import Path
import json,sys

root=Path(__file__).resolve().parents[2]
recipe=(root/'Tools/expedition/drygarden.py').read_text()+(root/'Tools/expedition/seedhouse.py').read_text()
assert 'SM_DryGardenBody' in recipe and 'SM_DryGardenHandle' in recipe
collision=(root/'Source/Morne/Overhang.h').read_text()
assert 'Branch.Contains(' in collision and 'Sample(X,Y,true)>Z' in collision
if len(sys.argv)<2:
    print('Dry Garden recipe source guard passed')
    raise SystemExit(0)

sys.path.insert(0,str(root/'Tools/expedition'))
import numpy as np
from assets import load
art=Path(sys.argv[1]).resolve()
manifest=json.loads((art/'manifest.json').read_text())
expected={'SM_DryGarden'+k for k in ('Body','Tools','Channel','Flow','Salt','Handle','Shutter','Lift','Street')}
meshes={m['name']:m for m in manifest['meshes'] if m['name'] in expected}
assert set(meshes)==expected
for name,m in meshes.items():
    fixed=name.endswith(('Body','Tools','Shutter','Lift','Handle'))
    assert m['mat']==('M_Spillway' if fixed else 'M_DryGarden')
mat=next(m for m in manifest['materials'] if m['name']=='M_DryGarden')
block=mat['blocks'][0]
assert block['inputs']['Flow']=='S:0' and block['inputs']['Salt']=='S:0'
for name,item in meshes.items():
    v,t=load(art/item['file'])
    assert len(v)>0 and len(t)>0
    assert np.isfinite(v[:,:3]).all()
    assert np.min(t)>=0 and np.max(t)<len(v)
print('Dry Garden authored bundle:',len(meshes),'meshes, material Flow/Salt dynamics and finite indexed geometry passed.')
