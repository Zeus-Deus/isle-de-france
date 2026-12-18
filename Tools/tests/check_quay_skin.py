"""A visible wet edge is not just the chalk high-water mark."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);shader=(p/'Tools/expedition/shaders/spillway.hlsl').read_text(encoding='ascii')
assert 'wickLine' in shader and 'receding' in shader, 'missing skin of water at the second pool'
mask=shader.split('float wickLine=')[1].split('float relief=')[0]
assert 'p.z' in mask and 'court' in mask and 'chain' in mask and 'pits.' in mask
assert 'receding' in shader.split('Rough=')[-1] and 'receding' in shader.split('Nrm=')[-1]
assert 'receding' in shader.split('return clamp')[-1] and 'chalk' in shader
assert 'Clock' not in mask and 'Camera' not in mask
if len(sys.argv)>2:
    recipe=json.loads((Path(sys.argv[2])/'manifest.json').read_text())
    mat=next(v for v in recipe['materials'] if v['name']=='M_Spillway');assert mat['blocks'][0]['code']==shader
print('Specular film, saturated stone and older chalk are separate; no swimming texture.')
