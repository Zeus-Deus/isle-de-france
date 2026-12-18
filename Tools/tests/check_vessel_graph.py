"""The launch must leave a physical wake in the same water as footsteps.
The material test does not replace checking a powered pass in Unreal."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);water=next(m for m in json.loads((p/'manifest.json').read_text())['materials'] if m['name']=='M_WestPass')
for b in water['blocks']:
    assert b['inputs'].get('VesselSea')=='Dynamic:T_Patch','no transformable wake in the sea'
    assert b['inputs'].get('StepSea')=='Dynamic:T_Patch' and 'liftAtShoe' in b['code']
    assert 'VesselOrigin' in b['code'] and 'HullAxis' in b['code'] and 'HullPlace' in b['code']
    assert 'Texture2DSampleLevel(VesselSea,VesselSeaSampler' in b['code'] and 'wakeLift' in b['code']
    if b['outputs'][0]=='Bend':assert '100.*waveZ' in b['code']
    else:assert 'wakeLace' in b['code'] and 'foam=saturate' in b['code'] and 'wakeSlope' in b['code']
print('Vertex and pixel displacements, foam and foot-scale waves share the same position map.')
