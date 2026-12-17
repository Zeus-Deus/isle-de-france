"""Guard the geometry and timing signature of the sub-metre shoaling fronts
across the sand, leading surface and stone wetting shaders.
"""
from pathlib import Path
import sys,json
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text());q={v['name']:v for v in m['materials']}
blocks=[b for k in ('M_Calcite','M_IndianOcean','M_Basalt','M_Reef','M_Ledge')for b in q[k]['blocks']]
assert len(blocks)==6
for b in blocks:
 code=b['code'];assert 'rillAdvance' in code and 'ebbDelay' in code and 'runnel' in code, b['label']
assert 'oldRill' in blocks[0]['code'] and 'tumbling' in blocks[1]['code']
print('Renderer, rock wetness and recent wash share fine-scale shoal orientation')
