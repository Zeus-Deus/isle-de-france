"""Qualify the wet interface independently of the beach tone curve."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=(p/'Tools/expedition/shaders/wetplate.hlsl').read_text()
assert 'float3 mirror=reflect(trace,face)'in s
assert 'mirrorHit'in s and 'mirrorPath'in s,'total internal reflection needs the lit bed, not a constant colour'
assert 'exp(-mirrorPath' in s and 'SceneTextureLookup' in s and '1.333' in s
assert 'aperture' in s and 'meniscus' in s and 'incline' in s, 'no moving port edge'
assert 'float3 flecks' in s and 'hit' in s and 'here' in s,'no parallax through matter in suspension'
assert 'float3 fluxBed' in s, 'missing short-path sun return from a rainy or shaded floor'
assert 'EyeTint' not in s and 'max(float3(0.,0.,0.),wetLight)' in s
print('Wet port, bed, volume and reflection paths present. Compare ungraded dry and wet poses.')
