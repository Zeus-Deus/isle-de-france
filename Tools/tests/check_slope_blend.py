"""A primitive boundary must not select a different soil or a new UV plane.
Hold world position and interpolated vertex basis fixed across the test edge.
"""
from pathlib import Path
import sys,json,re
p=Path(sys.argv[1]);q=json.loads((p/'manifest.json').read_text());m=next(t for t in q['materials'] if t['name']=='M_SpurBed');b=m['blocks'][0];code=b['code']
assert not re.search(r'dd[xy]\s*\(',code),'slope is flat per-triangle; visible facets on the graded bed'
assert not re.search(r'steep[^;]*\?',code),'UV plane switch at critical angle'
assert 'Parameters.TangentToWorld[2]' in code or 'VN' in b['inputs'].values()
assert 'T_DoleriteN' in b['inputs'].values() and 'T_SeamN' in b['inputs'].values()
print('Continuous normal-weighted mineral transition')
