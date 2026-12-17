"""Check that HISM card normals do not occlude their entire bounding rectangles in Lumen."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());trees=plan['stands']
assert any(s['trace'] and s['mesh'].endswith('Bark') for s in trees)
assert not any(s['trace'] and s['mesh'].startswith('SM_Filao') and s['mesh'].endswith('Leaf') for s in trees),'opaque ray proxy on a thin spray'
assert all(s['shadow'] for s in trees if s['mesh'].startswith(('SM_Filao','SM_Fronds')))
print('Lumen trunks and boughs, direct masked virtual shadows on fine sprays')
