"""One reproducible set of buildings, measurements, rolls and people.
The office cannot be published without working papers or the kit shaders.
"""
from pathlib import Path
import sys,json
here=Path(__file__).resolve().parents[2]
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text())
items={k:{v['name']:v for v in group}for k,group in plan.items()}
assert all(len(plan[k])==len(items[k]) for k in plan)
assert set(('SM_MeasureStreet','SM_Charge','SM_Clockwork','SM_Reed','SM_Flap','SM_Sump','SM_Headworks','SM_Carbon','SM_CarbonStand','SM_FieldSet','SM_Ornata','SM_Cleaner','SM_Beach'))<=set(items['meshes']),'no buildable pair of desks in the assembled world'
assert set(('M_Carbon','M_MeterWater','M_SurveyMetal','M_FieldSet','M_Neri','M_Senn'))<=set(items['materials'])
assert set(('T_RunSlips','T_Dispatches','T_FieldLetters','T_Neri','T_Senn'))<=set(items['textures'])
assert set(items.get('figures',{}))=={'SK_Senn','SK_Neri','SK_Oren','SK_Iri'}
assert all(v['mat'] in items['materials'] for k in ('figures','meshes') for v in plan[k])
for m in ('M_Neri','M_Senn','M_Oren','M_Iri','M_WardLinen','M_Carbon','M_MeterWater','M_FieldSet','M_SurveyMetal'):
    for b in items['materials'][m]['blocks']:
        for key in b['inputs'].values():
            if key.startswith(('T_','Dynamic:T_')):assert key.split(':')[-1] in items['textures'],(m,key)
for v in plan['figures']:
    assert v['rig']=='Rig_'+v['name'][3:] and (p/v['file']).stat().st_size>10000
print('Four workers and their coupled rigs, the public walk and all printed surfaces share one library.')
