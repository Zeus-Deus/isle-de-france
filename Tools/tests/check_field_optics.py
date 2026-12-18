"""CPU references and topological checks for a two-sided turning leaf, finder and wrist."""
from pathlib import Path
import numpy as np,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={v['name']:v for v in m['meshes']};assert 'SM_CurlLeaf' in q,'missing leaf geometry'
r,t=load(p/q['SM_CurlLeaf']['file']);assert len(t)>650
cover,_=load(p/q['SM_FieldPacket']['file'])
assert np.min(r[:,13])>np.max(cover[:,13]),'turning sheet shares switch side with page underneath'
assert np.mean(r[r[:,3]<-.9,13])!=np.mean(r[r[:,3]>.9,13])
for sign in [1,-1]:
    face=r[(r[:,3]*sign>.9)]
    assert len(face)>220 and .145<np.ptp(face[:,1])<.17 and .19<np.ptp(face[:,2])<.209
    assert np.min(face[:,10])>=0 and np.max(face[:,10])<=1
    assert abs(np.ptp(face[:,10])-.5)<.004 and np.mean(face[:,10])*(sign) < (.27 if sign>0 else -.73)
a=q['SM_CurlLeaf']['mat'];assert any(x['name']==a and any('Folio' in b['inputs'] and 'Previous' in b['inputs'] for b in x['blocks'])for x in m['materials'])
assert 'SM_Alignment' in q,'missing finder wire'
v,t=load(p/q['SM_Alignment']['file']);assert len(t)>90 and np.ptp(v[:,1])<.205 and np.abs(v[:,2]).max()<.056
assert np.linalg.norm(v[:,1:3],axis=1).min()>.004,'sight obstructed'
print('Two faces, thin stock, next and previous leaf, finder centre clear')
