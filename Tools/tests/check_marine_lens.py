"""The second, oblique wave family affects both the surface and its
refracted light on the bed, with the same frequency, scale and orientation.
Test the material source and exact shader digests of the reopened graphs.
"""
from pathlib import Path
import sys,json,re,hashlib
src=Path(sys.argv[1]);m=json.loads((src/'manifest.json').read_text());mats={q['name']:q['blocks'][0]for q in m['materials']}
a,b=[mats[k]['code'] for k in ('M_IndianOcean','M_Calcite')]
assert 'secondCycle' in b and 'crosswind' in b,'no second wave family in the transmitted light'
for key in ('crosswind','secondCycle','altP','secondA','secondB'):
 lines=[re.search(r'float(?:2x2|2)? '+key+r'=(.*?);',k)[1]for k in (a,b)]
 assert lines[0]==lines[1],(key,lines)
for k in (a,b):assert 'BladesSampler,secondA' in k and 'BladesSampler,secondB' in k
assert 'beamWarp' in b and 'swellSlope' in b and 'prismDepth' in b and 'groupContrast' in b
assert 'Bend' not in mats['M_Calcite']['outputs']
if '--reopen' in sys.argv:
 record=json.loads((src/'package-scan.json').read_text())['materials']
 for n in ('M_Calcite','M_IndianOcean'):
  assert record[n]['shader_digests'][0].lower()==hashlib.md5(mats[n]['code'].encode('ascii')).hexdigest()
print('The oblique group refracts through the same coordinate basis used on the water. Not a ground displacement.')
