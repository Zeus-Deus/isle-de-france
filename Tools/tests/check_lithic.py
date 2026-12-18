"""Challenge the scanning material with different shapes, not a scaled beach rock."""
from pathlib import Path
import sys,numpy as np,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());q={m['name']:m for m in lib['meshes']};surfaces={m['name']:m for m in lib['materials']}
assert 'M_Rindstone'in surfaces and surfaces['M_Rindstone']['instance']
assert 'M_DrySheaf' in surfaces and surfaces['M_DrySheaf']['instance']
counts=[]
for i in range(7):
    key=f'SM_Skarn{i}';assert q[key]['nanite'] and q[key]['mat']=='M_Rindstone'
    v,t=load(p/q[key]['file']);a,b,c=v[t,:3].transpose(1,0,2);cross=np.cross(b-a,c-a);n=v[t,3:6].mean(1);depth=np.linalg.norm(v[:,:3],axis=1)
    assert (np.einsum('ij,ij->i',cross,n)>0).mean()>.984
    volume=np.einsum('ij,ij->',cross,a)/6.
    assert volume>.055 and .35<depth.max()<1.28 and v[:,2].max()>.22 and v[:,2].min()<-.21
    assert np.ptp(v[:,13])>.31 and np.ptp(v[:,16])>.04
    assert 4000<len(t)<92000
    counts.append(np.ptp(v[:,:3],axis=0).round(2).tolist())
assert len(set(tuple(l)for l in counts))==len(counts)
for i in range(3):
    for tag in ('Pumice','Brush','Hay'):
        a,b=load(p/q['SM_'+tag+str(i)]['file']);assert b.shape[0]<4000 and a[:,2].min()<.005<np.max(a[:,2])
print('Seven separate mineral habits, blade, pebble and dry branch litter')
