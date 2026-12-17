"""Finite-volume run-up profiles should be a shared input of all near water,
wetting and direct contact code paths. Mesh displacement is not a normal map."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in lib['materials']}
for b in mats['M_Calcite']['blocks']+mats['M_IndianOcean']['blocks']:
    assert b['inputs'].get('Swash')=='T_Swash' and b['inputs'].get('BoreMix')=='S:1','missing field in '+b['label']
    assert 'Texture2DSampleLevel(Swash,SwashSampler' in b['code'] and 'swashPhase' in b['code']
with np.load(p/'swash-profile.npz') as data:
    h=data['surface'];vel=data['speed'];foam=data['foam']
    a=cv2.imread(str(p/'T_Swash.png'),cv2.IMREAD_UNCHANGED)[:,:,[2,1,0,3]].astype('f')/255.
    assert a.shape==(1024,1024,4)
    dh=abs((a[:,:,0]-.5)*.64-h);dv=abs((a[:,:,1]-.5)*6.4-vel);df=abs(a[:,:,2]-foam)
    print('max errors packed: height, speed, foam',dh.max(),dv.max(),df.max())
    assert dh.max()<.00127 and dv.max()<.0126 and df.max()<.00197
    assert np.mean(a[:,:,3]>.03)>.003
