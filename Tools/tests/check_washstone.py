"""The wave section is referenced by the rock material automatically.
Diagnostic-only parameters must not alter unselected dry shaded rocks.
"""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={v['name']:v for v in m['materials']}
for label in ['M_Basalt','M_Reef','M_Ledge']:
 b=q[label]['blocks'][0];assert b['inputs'].get('Swash')=='T_Swash' and b['inputs'].get('Rinse')=='S:1','no transport into '+label
 assert 'rockReach' in b['code'] and 'capillaryFront' in b['code'] and 'Texture2DSampleLevel(Swash,SwashSampler' in b['code']
 assert 'Glow' not in b['outputs']
print('Intertidal stone material reacts to the same moving run-up as sand and wave lip.')
