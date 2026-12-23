"""Installed street inventory, not a second or staged map. Pass a full ART directory."""
from pathlib import Path
import sys,json

root=Path(__file__).resolve().parents[2]
art=Path(sys.argv[1])
lib=json.loads((art/'manifest.json').read_text())
items={q['name']:q for group in lib.values() for q in group}
assert len(items)==sum(map(len,lib.values()))
assert set(('SM_Undercroft','SM_FreightStair','SM_FreightLinen','SK_Oren','SM_FilterFan','T_SandGrain'))<=set(items)
assert 'SM_WashPass' in items,'no exit below intake'
required={'M_Spillway':['SM_WashPass','SM_GlassTurn','SM_BreadOven'],
          'M_GatherLens':['SM_GatherLens'],
          'M_SurveyMetal':['SM_OvenStock','SM_MarkedLoaf','SM_GatherLight'],
          'M_RowStone':['SM_Row'+s+str(i) for i in range(1,5) for s in ('Flags','North','South','Soffit')]}
for mat, names in required.items():
    assert mat in items,mat
    for n in names:
        m=items[n]
        assert m['mat']==mat and m['file']==n+'.bin' and not m['collision'] and not m['nanite']
        assert (art/m['file']).stat().st_size>5000
for n in ('M_RowStone','M_GatherLens'):
    m=items[n];b,=m['blocks']
    assert not m['mask'] and not m['double'] and m['kind']=='surface'
    for value in b['inputs'].values():
        if value.startswith('T_'):assert value in items and (art/items[value]['file']).is_file(),value
    assert 'SceneTexture' not in b['code'] and 'TimeSec' not in b['code']
    assert 'Albedo'==b['outputs'][0] and 'Nrm' in b['outputs']
    assert ('Glow' in b['outputs'])==(n=='M_GatherLens')
    assert 'Vertex' in b['inputs'].values()
assert 'courtware.build(lib)' in (root/'Tools/expedition/intake.py').read_text()
assert (art/'placement.json').exists()
print('Complete fitted street and sealed alternate, oven and lens graph,',sum(map(len,required.values())),'new meshes.')
