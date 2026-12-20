"""Exercise the full intake assembly on top of a prepared coast. The regular
build, not an isolated export of the hoist, must supply the moving parts.
Usage: check_freight_library.py JOINED [PREVIOUS_COAST_WITH_SEATING]
"""
from pathlib import Path
import sys,json,struct

art=Path(sys.argv[1]);records=json.loads((art/'manifest.json').read_bytes())
names={p['name']:p for p in records['meshes']};assert len(names)==len(records['meshes'])
labels={v['name'] for v in records['materials']}
for part in ('FreightTray','FreightRings','FreightWheel','FreightLine','FreightShoe',
             'FreightFork','FreightFrame','FreightHatch','FreightStair','Undercroft',
             'SlingDock','FilterSling','ClayDisc','MeasureStreet','Headworks'):
    name='SM_'+part
    assert name in names,('the intake library lost',name)
    m=names[name];hard=part not in ('FreightStair','Undercroft','MeasureStreet','Headworks')
    assert m['mat']==('M_SurveyMetal' if hard else 'M_Spillway') and m['mat'] in labels
    assert not m['collision'] and not m['nanite']
    with (art/m['file']).open('rb') as f:header,v,t,flags=struct.unpack('<4I',f.read(16))
    assert header==0x314d5349 and not flags and v>60 and t>100
    assert (art/m['file']).stat().st_size==16+v*72+t*12
    print(name,m['mat'],v,t)
if len(sys.argv)>2:
    prior=Path(sys.argv[2])
    assert (art/'placement.json').read_bytes()==(prior/'placement.json').read_bytes()
    before=json.loads((prior/'manifest.json').read_bytes())
    for tag in ('SM_Beach','SM_Contact','SM_Returns','SM_DryGardenBody','SM_DryGardenChannel'):
        item,=[p for p in before['meshes'] if p['name']==tag]
        assert names[tag]==item and (art/item['file']).read_bytes()==(prior/item['file']).read_bytes(),tag
print('Both levels, moving parts and upper handoff share one build.')
