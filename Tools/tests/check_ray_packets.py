"""Make local transmission sensitive to changes in the solar spectrum, not
an extra tiling noise map. A step focus must remain independent of it."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());q=next(m for m in plan['materials'] if m['name']=='M_Calcite')['blocks'][0]
assert 'beamWarp' in q['code'] and 'packetSlope' in q['code'] and 'rayGain' in q['code'],'oblique geometry is not refracting the sun'
assert q['inputs']['Blades']=='T_Blades' and q['inputs']['FocusAmount']=='S:1'
assert 'sunProjection' in q['code'] and 'SolarGain*irradianceRatio' in q['code'] and 'min(1.42' in q['code']
assert 'Bend' not in q['outputs']
print('Mixed spectral train contributes to solar transmission, on a fixed receiver')
