"""With the palm off the cliff the tips extend, then re-form the load-bearing hook."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);q=json.loads((p/'manifest.json').read_text());m={v['name']:v for v in q['materials']}
assert 'M_EdgeGrip'in m,'only a rigid hook'
a,b=m['M_EdgeGrip']['blocks'];assert b['outputs']==['Bend']
for key in ('Uncurl','Knuckle','Raised','Inward','Flex'):
    assert key in b['inputs'] and key in b['code']
v,f=load(p/'SM_EdgeGrip.bin');skin=v[v[:,12]==5];weight=skin[:,13];x,y,z=skin[:,:3].T
assert min(weight)>=0 and max(weight)>.96 and np.all(weight[(z<.065)|(y<-.054)]==0)
# Rotation about the proximal fold rather than widening all digit pads in place.
a=1.18*weight;dz=(x-.010)*np.sin(a)+(z-.108)*(np.cos(a)-1);newx=.01+(x-.010)*np.cos(a)-(z-.108)*np.sin(a)
for centre in [-.033,-.011,.010,.030]:
    m=(abs(y-centre)<.007)&(x>.035)&(z>.094);assert m.sum()>42
    assert max(z[m]+dz[m])>.147 and np.max(newx[m])<.055
assert (v[v[:,12]==6,13]>.95).mean()>.65
print('Thumb remains opposed, all four digit pads unfurl and nails follow')
