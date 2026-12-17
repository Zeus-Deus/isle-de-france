"""The in-engine water color scale fades with path length. Make sure a
second optical sample reaches the actual receiving grains, even in a thin
film. Reject moving the ground, duplicate uplift, or unregistered shaders.
"""
from pathlib import Path
import sys,json,hashlib
src=Path(sys.argv[1]);q={m['name']:m for m in json.loads((src/'manifest.json').read_text())['materials']}
sand,water=[q[n]['blocks'][0] for n in ('M_Calcite','M_IndianOcean')]
assert sand['inputs'].get('StepSea')==water['inputs']['StepSea']=='Dynamic:T_Patch','grain surface has no shoe-wave light input'
assert sand['inputs']['StepOrigin']==water['inputs']['StepOrigin']=='V:0,0,0'
assert all('Bend' not in b['outputs'] for b in q['M_Calcite']['blocks'])
assert sand['inputs']['CuffFocus']==water['inputs']['CuffFocus']=='S:1'
for b in (sand,water):assert all(token in b['code']for token in ('BeamDensity','jacobian','sunEntry','refract(','lightUV'))
assert 'StepSea' in sand['code'] and 'irradianceRatio' in sand['code'] and 'waveZ-height' in sand['code']
if '--reopen' in sys.argv:
    record=json.loads((src/'package-scan.json').read_text())['materials'];
    for key in ('M_Calcite','M_IndianOcean'):
        assert record[key]['shader_digests'][0].lower()==hashlib.md5(q[key]['blocks'][0]['code'].encode('ascii')).hexdigest()
print('Grains and water share the solar transfer, no displaced terrain')
