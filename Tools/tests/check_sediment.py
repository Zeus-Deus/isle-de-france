"""A distant feature crossing a ray cannot re-randomise all intervening suspended matter."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=(p/'Tools/expedition/shaders/wetplate.hlsl').read_text(encoding='ascii')
assert 'column.a*smoothstep(.03,.84,curl)' not in s and 'throughPath' in s,'suspended sediment evaluated at a single unstable midpoint'
assert 'sedimentMass' in s and 'wetSample' in s and 'ChartSampler' in s and 'log(' in s
assert 'max(float3(0.,0.,0.),wetLight)' in s and 'wetLight=hdr*' not in s,'diagnostic shader'
print('Bounded depth-stratified plume. Verify locked entry grain, contrast, hands and open-water colour in engine.')
