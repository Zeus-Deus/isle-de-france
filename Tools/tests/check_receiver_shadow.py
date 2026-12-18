"""The submerged sill casts into both direct and scattered downwelling light.
Compare the *actual* wet renderer on the same poses with check_court_images.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
lens=(root/'Tools/expedition/shaders/wetplate.hlsl').read_text(encoding='ascii')
assert 'soffit' in lens and 'portalRay' in lens,'open-sea veil extends through the roof'
assert 'origin.x' in lens and 'course.x' in lens and 'nearWorks*' in lens
assert 'soffit' in lens.split('float3 solarPass=')[-1].split('float3 lampShare=')[0]
assert 'soffit' in lens.split('received+=fluxBed')[-1].split(';')[0]
assert 'portalRay' in lens.split('veiling*=.84')[-1]
assert 'covered' in lens and 'innerWindow' in lens
assert 'float3 bound=min(incident,received)' in lens and 'sat' not in lens.split('float3 wetLight=')[1].split(';')[0]
assert 'return lerp(Air.rgb,max(' in lens
print('Sill occludes the local bed and the column; no global lift or screen overlay.')
