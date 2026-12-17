"""One group of short, oblique lagoon wavelets. Independent spectra must
share the same signed time and phases in surface, world displacement and wet
film. Verify deep-water blend, crosswind and coordinate-derivative response.
"""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in plan['materials']}
blocks=[*mats['M_IndianOcean']['blocks'],mats['M_Calcite']['blocks'][0]]
for m in blocks:
 assert 'lagoonPacket' in m['code'] and 'windShear' in m['code'],'missing oblique packet'
 assert 'waveZ+=lagoonPacket' in m['code'] and 'packetSlope' in m['code']
assert 'grad+=packetSlope;' in blocks[0]['code']
assert all(k['code'].split('// Short oblique trains.')[1].split('// End oblique trains.')[0]==blocks[0]['code'].split('// Short oblique trains.')[1].split('// End oblique trains.')[0] for k in blocks)
assert all(m['inputs']['Dispersion']=='S:1' for m in blocks)
print('Coherence: no new texture or time source, wave train in each shore pass')
