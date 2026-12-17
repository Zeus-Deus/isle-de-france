"""Avoid projecting a life-size submerged colony at eye height. Shoreline wear and body clearance share actual mesh space."""
from pathlib import Path
import json,sys,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
from terrain import coast
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());g=Ground(p)
poses=np.array([i for k in plan['stands'] if k['mesh'].startswith(('SM_WrackShell','SM_WrackFinger','SM_WrackColony')) for i in k['poses']]);x,y,z=poses[:,:3].T*.01;edge=y-coast(x);a=(edge<-.83)&(abs(x)<54)&(edge>-5.5)
print('Pieces of shallow rubble:',a.sum());assert a.sum()>380,'no submerged fragments on sand'
L=poses[a];K=cKDTree(L[:,:2]);s=K.query(L[:,:2],k=2)[0][:,1]
assert np.median(s)<23 and np.max(L[:,8])<1.6 and np.max(abs(z[a]-g.height(x[a],y[a])))<.009
assert np.std(L[:,6])>.12,'all whole colonies rather than broken and partial fragments'
print('Seabed rubble settled, median nearest neighbour (cm)',np.median(s))
