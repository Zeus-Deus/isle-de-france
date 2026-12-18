"""A spot, not a flood or a white decal on glass. Verify its saved lighting too."""
from pathlib import Path
import sys,re,math
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
b=(p/'Source/Morne/Below.cpp').read_text();lens=(p/'Tools/expedition/shaders/wetplate.hlsl').read_text()
angle=lambda key:float(re.search(r'Set'+key+r'ConeAngle\(([\d.]+)f\)',b)[1]);outer,inner=angle('Outer'),angle('Inner')
flux=float(re.search(r'SetIntensity\(float\(([\d.]+)\*Power\)',b)[1]);candela=flux/(2*math.pi*(1-math.cos(math.radians(outer))))
print('Torch',flux,'lm,',round(candela),'cd, outer and inner half angles',outer,inner)
assert 4.5<=outer<=7 and 2.5<=inner<outer and 43000<candela<96000,'beam wider than a compact survey torch'
assert 'SetCastShadows(true)' in b and 'ELightUnits::Lumens' in b
assert 'LampRay' in lens and 'LampStart' in lens and 'Optical.z' in lens
print('Survey spot via a shadow-casting lamp at the hand; check real rock and silt.')
