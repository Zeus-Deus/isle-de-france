"""Register a real local patch against the HISM geometry and check the new
substrate input is deterministic, bounded and not a repeating tiled noise mask."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);name='T_Drift';src=p/(name+'.png');assert src.exists(),'no shore-specific deposition map'
a=cv2.imread(str(src),-1)[:,:,[2,1,0,3]]/255.;assert a.shape==(2048,4096,4)
# 128 x 64 m local patch. Channels are debris, dark mineral, reef and shade fall.
def sample(x,y,r=.48):
 i=round((x+64)*32);j=round((y+36)*32);n=int(r*32);return a[j-n:j+n,i-n:i+n].mean((0,1))
base=sample(.5,4.2);rock=sample(-8.3,.09);tree=sample(-7.9,9.459);wade=sample(4.5,-.65)
print('deposition near sandy lane / ledge / filao / shallows',np.round([base,rock,tree,wade],2))
assert rock[1]>.58 and rock[1]-base[1]>.38 and tree[3]>.61 and base[3]<.19
assert base[2]<.16 and wade[2]<.27 and np.percentile(a[100:620,300:-300,2],95)>.38,'irregular reef growth, not a dye over the entire lagoon'
assert np.std(a[840:1320,512:-512,0])>.07
assert not np.array_equal(a[:,1024:2048],a[:,2048:3072]);assert a.max()<=1 and a.min()>=0
m=json.loads((p/'manifest.json').read_text());q={k['name']:k for k in m['materials']}
for label in ['M_Calcite','M_IndianOcean']:
 b=q[label]['blocks'][0];assert b['inputs']['Drift']==name and 'DriftSampler' in b['code']
print('Spatially registered sand and water contact texture')
