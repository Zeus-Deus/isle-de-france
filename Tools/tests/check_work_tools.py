"""Both employees must have real tools in the same library as the workers."""
from pathlib import Path
import sys,json,struct
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());root=Path(__file__).resolve().parents[2]
parts={m['name']:m for m in plan['meshes']};materials={m['name'] for m in plan['materials']}
owner=(root/'Source/Morne/IntakeCrew.cpp').read_text()
assert {v['name'] for v in plan['figures']}=={'SK_Senn','SK_Neri','SK_Oren','SK_Iri'}
assert not {n for n in parts if n.startswith('SM_Sample') and n!='SM_SampleCup'}
for key in ('SM_SampleCup','SM_SlingDock','SM_FilterSling','SM_ClayDisc'):
    assert key in parts,(key,'a working shift cannot use empty hands')
    m=parts[key];mat='M_Spillway' if key=='SM_SampleCup' else 'M_SurveyMetal'
    assert m['mat']==mat and mat in materials and not m['nanite'] and not m['collision']
    buf=(p/m['file']).read_bytes();magic,n,t,flags=struct.unpack_from('<4I',buf)
    assert magic==0x314d5349 and 300<t<30000 and not flags and len(buf)==16+n*72+t*12
    assert owner.count('TEXT("'+key+'")')==(2 if key=='SM_ClayDisc' else 1)
    print(key,n,t,mat)
for name in ('M_Senn','M_Neri','M_Oren','M_Iri'):
    skin,=[m for m in plan['materials'] if m['name']==name];assert skin['skeletal'] and skin['blocks'][0]['inputs']['Wet']=='S:0'
print('The tool inventory matches the public and staff sides of the counter.')
