"""The transported shoe field must exist in the actual water mesh vertex
and pixel graphs, without disturbing sand positions or translating offshore.
"""
from pathlib import Path
import sys,json
src=Path(sys.argv[1]);q={m['name']:m for m in json.loads((src/'manifest.json').read_text())['materials']}
blocks=q['M_IndianOcean']['blocks'];assert len(blocks)==2 and blocks[1]['outputs']==['Bend']
for b in blocks:
    assert b['inputs'].get('StepSea')=='Dynamic:T_Patch' and b['inputs'].get('StepOrigin')=='V:0,0,0','missing transported step field'
    assert all(t in b['code']for t in ('float2 stepUV=','Texture2DSampleLevel(StepSea','waveZ+=radiated','stepSlope+=radiated'))
# The sand can receive the refracted beam, but never the wave displacement.
assert all('Bend' not in b['outputs'] and 'waveZ+=radiated' not in b['code'] for b in q['M_Calcite']['blocks'])
assert 'swellSlopeY)+stepSlope' in blocks[0]['code'] and 'through=refract(inRay,Nrm' in blocks[0]['code']
print('C++ wake feeds real water positions, normals and Snell projection, not a screen overlay')
