"""Regress the bare marine apron and an unnaturally continuous rim of trees."""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from sounding import west,point_z
p=Path(sys.argv[1]);data=json.loads((p/'placement.json').read_text());groups=[k for k in data['stands'] if k['folder']=='Headland']
assert groups,'B has no coastal vegetation'
assert all(not k['collision'] and not k['trace'] and k['cull']>=171000 for k in groups)
byname={k['mesh']:np.asarray(k['poses'])for k in groups}
assert np.array_equal(byname['SM_FilaoFarBark'],byname['SM_FilaoFarLeaf'])
heads=np.concatenate([v for k,v in byname.items() if k.startswith('SM_Islet')]);pine=byname['SM_FilaoFarBark']
for v in [heads,pine]:
 x,y,z=v[:,:3].T*.01;d=y-west(x);clearance=point_z(x,d)-8.*np.clip((y-58.)/97.,0.,1.)**2*(3.-2.*np.clip((y-58.)/97.,0.,1.))-z
 assert min(x)>180 and min(d)>9. and min(z)>-2.85 and max(z)<4.2
 assert min(clearance)>.11 and max(clearance)<2.78
 assert v[:,6].std()>.167
print('Headland islets, casuarinas, p10,50,90 distances m',len(heads),len(pine),np.percentile(cKDTree(heads[:,:2]*.01).query(heads[:,:2]*.01,k=2)[0][:,1],[10,50,90]))
assert 1300<len(heads)<4150 and len(pine)>124
assert np.sum(np.diff(np.histogram(pine[:,0]/100.,bins=32)[0])!=0)>17
