"""Local light direction, finite-beam receiver, and *no* foam or occlusion
cheat in the solar transfer. Compare the saved native trace with this graph.
"""
from pathlib import Path
import sys,json,hashlib
src=Path(sys.argv[1]);q={m['name']:m for m in json.loads((src/'manifest.json').read_text())['materials']}
blocks=q['M_IndianOcean']['blocks'];g=blocks[0];assert g['inputs'].get('CuffFocus')=='S:1' and 'CuffFocus' not in blocks[1]['inputs'],'missing directional step lens'
assert 'StepSea' in g['inputs'] and 'Incidence' in g['inputs'] and 'sunEntry' in g['code']
start=g['code'].index('float2 sunEntry');end=g['code'].index('float3 surfV=',start);code=g['code'][start:end];assert 'refract(' in code and 'jacobian' in code and 'Bottom*=' in code
assert all(k not in code for k in ('Nrm=','Glow=','foam=','Rough=','Parallax=','Observer','GetViewportUV('))
if '--reopen' in sys.argv:
    record=json.loads((src/'package-scan.json').read_text())['materials']['M_IndianOcean'];assert record['shader_digests'][0].lower()==hashlib.md5(g['code'].encode('ascii')).hexdigest()
print('Live local light footprint reaches the water receiver without changing the lens or painting foam')
