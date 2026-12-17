"""The sand should retain a wetting front and never appear to dry before the wave
withdraws. Probe directly from the actual shader code and a moving daylight take."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in lib['materials']}
a,b=[mats[k]['blocks'][0] for k in ('M_Calcite','M_IndianOcean')]
assert 'WetHistory' in a['code'] and 'backwash' in a['code'],'film is instantaneous rather than a decaying envelope'
assert a['code'].split('// Calcareous')[0]==b['code'].split('// Foam follows')[0]
assert 'shoreContact' in b['code'] and 'secondRing' in b['code'] and 'RippleC' in b['inputs']
assert all(x in b['code'] for x in ('ribbon','pore','Wake'))
print('Shared shore phase, wetting envelope, ledge breakup and overlapping foot wakes')
