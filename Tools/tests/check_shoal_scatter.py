"""Require clearer water in the quiet shallow pools without removing the
coloured column, wave-local aeration or moving the sea geometry."""
from pathlib import Path
import sys,json,re,hashlib,numpy as np
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q['blocks'] for q in plan['materials']}
sea,offset=[q['code']for q in mats['M_IndianOcean']];bed=mats['M_Calcite'][0]['code']
assert 'float settling=' in sea and 'float suspended=' in sea, 'no distinction between a calm and an actively stirred column'
assert 'settling' not in offset and 'settling' not in bed
assert 'nearScatter*=' in sea.split('float settling=')[1] and 'suspended' in sea.split('float settling=')[1] and 'churn' in sea.split('float suspended=')[1].split(';')[0]
assert 'float transverseFocus=' in bed and 'bankSlope' in bed.split('float transverseFocus=')[1].split(';')[0]
assert 'crossing' in sea and 'sandplume' in sea and 'float3 nearAbsorb' in sea
assert not 'Observer' in sea.split('float suspended=')[1].split('Scatter=lerp(')[0]
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text())['materials']
 for name in ('M_IndianOcean','M_Calcite'):
  assert [h.lower() for h in scan[name]['shader_digests']]==[hashlib.md5(q['code'].encode('ascii')).hexdigest()for q in mats[name]]
print('Wave-dependent column attenuation; separate bed transfer and offshore plume.')
