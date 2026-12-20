"""Scope a mixed MCP batch strictly to the named packages. Validate the plan
before connecting; an unchecked typo must not cause unrelated name matches."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
import author
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text());assert hasattr(author,'planned'),'no scoped multi-category authoring plan'
plan=author.planned(m,'assets',['M_Calcite','M_IndianOcean','T_Drift'])
assert list(plan)==['textures','materials'] and [[e['name'] for e in v]for v in plan.values()]==[['T_Drift'],['M_Calcite','M_IndianOcean']]
assert list(author.planned(m,'all',None))==['textures','materials','meshes']+(['figures'] if m.get('figures') else [])
for stage,tokens in [('textures',['SM_Sea']),('assets',['T_Drift','M_DoesNotExist']),('meshes',['SM_Beach','SM_Beach']),('all',[])]:
 try:author.planned(m,stage,tokens)
 except ValueError:pass
 else:raise AssertionError((stage,tokens))
assert not author.planned(m,'verify',None) and not author.planned(m,'scene',None)
print('Selected material and texture recipes, no mesh side effects; typos vetoed before editor call')
