"""A visitor and a household must use the same clay as the freight crew.

Read the regular combined build, not the individual fit studies. Follow up with
check_bearhand.py, check_hearth.py, and a cold check of resident mesh LODs.
"""
from pathlib import Path
import json,sys

art=Path(sys.argv[1])
plan=json.loads((art/'manifest.json').read_bytes())
meshes={r['name']:r for r in plan['meshes']}
assert len(meshes)==len(plan['meshes']) and (art/'placement.json').is_file()
assert {'SM_FilterSling','SM_ClayDisc','SM_PacketHand','SM_Undercroft','SM_MeasureStreet',
        'SM_FreightLinen','SM_FreightPost','SM_SandRunner'}<=meshes.keys()
for stem in ('FilterCradle','FilterFan','FilterHearth','BearHand1','BearHand2','BearHand3','BearHand4'):
    name='SM_'+stem
    assert name in meshes,('missing from the ordinary loaded street',name)
    row=meshes[name]
    # The open dive hand is built with the diving kit, not the sea wall.
    assert row['mat']==meshes['SM_PacketHand' if 'Hand' in stem else 'SM_FilterSling']['mat']
    assert row['file']==name+'.bin' and (art/row['file']).stat().st_size>10000
    assert not row['collision'] and not row['nanite']
# Don't bake delivery poses with a second copy of the charge or its sling.
assert sorted(p for p in meshes if p.startswith('SM_ClayDisc'))==['SM_ClayDisc']
assert sorted(p for p in meshes if p.startswith('SM_FilterSling'))==['SM_FilterSling']
print('One sling design, one filter design, both seats, four active grips and the draught wheel.')
