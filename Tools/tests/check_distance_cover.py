"""Read-back of far terrain dressing from compiled poses, in world space."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from traverse import Thread
p,bed=map(Path,sys.argv[1:]);sets=json.loads((p/'placement.json').read_text())['stands'];t=Thread()
patches=[v for v in sets if v['mesh'].startswith('SM_Islet')]
assert len(patches)>=4,'the peninsula is bald at 250m'
assert all(v['cull']>=135000 and not v['trace'] and not v['collision']for v in patches)
q=np.vstack([v['poses'] for v in patches]);xy=q[:,:2]*.01;u,k=t.kd.query(xy)
assert np.min(u)>18. and np.min(xy[:,1])>25 and np.min(q[:,2])> -500
assert np.sum((xy[:,1]<360)&(abs(xy[:,0])<416))>850
assert not np.any((xy[:,1]>660)&(abs(xy[:,0]+154.54)<45.))
h,n=Field(bed).surface(xy);assert np.isfinite(h).all()
assert np.max(q[:,2]*.01-h)<.012 and np.min(q[:,2]*.01-h)>-2.85
print('Distant woodland patches',len(xy),'route clearance m',min(u),'max distance from footing',max(q[:,2]*.01-h))
