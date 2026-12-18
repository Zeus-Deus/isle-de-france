"""Guard the aperture where the geometric sea can cross the near clip plane.
Do not treat unattenuated terrain behind a clipped wave as a dry pixel.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
lens=(root/'Tools/expedition/shaders/wetplate.hlsl').read_text(encoding='ascii')
prior=lens.split('return Air.rgb;')[0]
assert 'physicalHit' in prior and 'crestHit' in prior and 'waterBehind' in prior,'dry branch before hit classification'
cap=prior.split('float waterBehind=')[1].split('float wet=')[0]
assert 'physicalHit.z' in cap and 'toBody' in cap and 'WakeLevel.x' in cap and '1.-crestHit' in cap
assert 'covered' in cap and 'max(' in prior.split('float wet=')[-1] and 'aperture' in prior.split('float wet=')[-1]
assert 'View.PreExposure' in lens and 'throughPath' in lens and 'meniscus' in lens and 'saturate(Air.rgb)' not in lens
print('Clipped face: projected bed stays in water, unoccluded air and close limbs keep their own paths. Verify in moving frames.')
