"""The dying part of a plunging reef wave should travel separately from
its crest. Verify shared deformation and foam state on all saved surfaces.
"""
from pathlib import Path
import sys,json,re,hashlib,numpy as np
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q['blocks'] for q in plan['materials']}
sea,offset=[q['code']for q in mats['M_IndianOcean']];bed=mats['M_Calcite'][0]['code']
assert all('float rollerRun='in v and 'float curlingMass=' in v and 'float leftBehind='in v for v in (sea,offset,bed)),'no travelling secondary crest'
prot=[v[v.index('float rollerRun='):v.index('float waveZ =')]for v in (sea,offset,bed)];assert prot[0]==prot[1]==prot[2]
assert 'leftBehind' in sea.split('float surf =')[1] and 'curlingMass' in sea.split('float surf =')[1] and 'afterWash' in sea
assert 'Observer' not in prot[0] and 'Screen' not in prot[0];assert 'breaker' in prot[0] and 'lipEnergy' in prot[0] and 'crestPhase' in prot[0]
a=float(re.search(r'heave\+=([.0-9]+)\*curlingMass',sea)[1]);assert .24<a<.64
x=np.linspace(-70,70,2000);b=np.exp(-.0068*x*x);assert (b*a)[abs(x)>31].max()<.0012
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text())['materials']
 for name in ('M_IndianOcean','M_Calcite'):
  assert [h.lower() for h in scan[name]['shader_digests']]==[hashlib.md5(q['code'].encode('ascii')).hexdigest()for q in mats[name]]
print('Moving crest, offset and bed share the same deformation. Secondary envelope',a,'m.')
