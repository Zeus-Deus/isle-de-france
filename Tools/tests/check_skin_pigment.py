"""Check regional flesh/crust separation without making skin glossy, or
adding lighting to cloth. Mechanical material gate; real image QC is separate."""
from pathlib import Path
import sys,hashlib,json,numpy as np
p=Path(sys.argv[1]);mats={q['name']:q['blocks'] for q in json.loads((p/'manifest.json').read_text())['materials']}
s=mats['M_Stride'][0]['code'];assert 'float flush=' in s and 'cuticle' in s,'no pigment response around warmer joints and keratin'
assert 'nail' in s.split('float flush=')[1] and 'Tone.r' in s and 'Tone.g' in s and 'melanin' in s and 'Cavity' not in s
assert 'Nrm=' in s.split('float nail=')[1] and 'Glow' not in s
file=p/'SM_ShadowArm.bin';_,nv,nf,_=map(int,np.fromfile(file,'<u4',4));v=np.memmap(file,'<f4',mode='r',offset=16,shape=(nv,18));sel=(v[:,12]==5)&(v[:,2]<-.57);c=v[sel,14:17];ratio=c[:,0]/c[:,1];assert np.ptp(ratio)>.18
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert scan['materials']['M_Stride']['shader_digests'][0].lower()==hashlib.md5(s.encode('ascii')).hexdigest()
print('Skin response attached to vertex pigment; no camera tint or emissive cloth.')
