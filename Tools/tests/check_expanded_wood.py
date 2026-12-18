"""Validate the assembled layers; every islet is accounted for by its
actual substrate. The spur test makes assumptions about height and camera
exclusion that do not apply on the sand spit or in the ravine."""
from pathlib import Path
import sys,subprocess,tempfile,json
p,bed,rock,crown,landmark=map(Path,sys.argv[1:]);g=json.loads((p/'placement.json').read_text());q=Path(__file__).parent
parts=[v for v in g['stands'] if v['mesh'].startswith('SM_Islet')]
assert {v['folder'] for v in parts}=={'Spur','Ravine','Headland'}
assert all(not v['trace'] and not v['collision'] for v in parts)
fig=json.loads((landmark/'placement.json').read_text());assert len(fig['stands'])==2
assert g['stands'][-2:]==fig['stands'] and len([v for v in g['stands'] if v['folder']=='Windbreak'])==2,'missing the broken fig'
assert fig['clearing'] and g['clearing'][-len(fig['clearing']):]==fig['clearing']
for key in ('Spur','Ravine','Headland'):
    group=[v for v in parts if v['folder']==key]
    print(key,len(group),sum(len(v['poses'])for v in group),'roots',flush=True)
    assert len(group)>=(6 if key=='Ravine' else 4) and len({v['mesh'] for v in group})==len(group)
def check(name,*args):subprocess.run([sys.executable,'-IB',q/('check_'+name+'.py'),*args],check=True)
with tempfile.TemporaryDirectory() as tmp:
    data=dict(g,stands=[v for v in g['stands'] if v['folder']=='Spur'])
    Path(tmp,'placement.json').write_text(json.dumps(data));check('distance_cover',tmp,bed)
check('windward_cover',p,bed,rock,crown);check('headland',p);check('windbreak',landmark,bed);check('trail_field',p)
