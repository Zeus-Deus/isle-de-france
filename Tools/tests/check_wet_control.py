"""Validate the material-isolation controls used to compare boot colour.
Dry cloth must mean *dry*, not the previous hardcoded average-sea stain.
"""
from pathlib import Path
import sys,json
src=Path(sys.argv[1]);lib=json.loads((src/'manifest.json').read_text());q={m['name']:m for m in lib['materials']}
for b in q['M_IndianOcean']['blocks']:
    assert all(x in b['inputs'] for x in ('MotionL','MotionR','AnkleL','AnkleR')) and 'liftAtShoe' in b['code']
s=q['M_Stride']['blocks'][0];assert s['inputs'].get('Wick')=='V:-8,-1,-8'
assert 'P.z*.01' in s['code'] and 'Wick.y' in s['code'] and 'float wet=0.' in s['code'],'neutral garment still wet at every Z below 7 cm'
assert 'Wick.x' in s['code'] and 'Wick.z' in s['code']
print('Air-side wicking is object-relative; liquid meniscus driven by the two actual shoes')
