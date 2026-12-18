"""Each frame records the two articulated foot targets, with plant state and support."""
from pathlib import Path
import numpy as np,sys,json,csv
p=Path(sys.argv[1]);j=json.loads((p/'take.json').read_text()); f=p/'footing.csv';assert f.exists(),'no IK contact record'
rows=list(csv.DictReader(f.open())); assert len(rows)==j['frames']*2 and j['body']==1
q=[np.array([[float(r[c]) for c in ('x','y','z','yaw','clearance','lift','span','swing')] for r in rows if int(r['leg'])==k]) for k in [0,1]]
for m in q:
    assert np.isfinite(m).all(); planted=m[:,7]==0
    if j['route']=='shoalstudy':
        assert not planted.any() and np.all(m[:,7]==1.) and np.all(m[:,4]==0.),'no standing or plant claims in a submerged hold'
    else:
        assert planted.sum()>0 and max(abs(m[planted,4]))<1.6 and min(m[:,4])>-2
    assert np.max(m[:,6])<85.5 and np.min(m[:,6])>31
    if len(m)>120 and j['route']=='input':
        assert np.sum(m[:,7]>0)>10 and np.max(m[:,5])>4 and np.max(m[:,5])<19
        assert np.max(np.linalg.norm(np.diff(m[:,:3],axis=0),axis=1)[planted[1:]&planted[:-1]])<.35,'planted foot slides'
    print('plant / swing',planted.sum(),(~planted).sum(),'clearance and shin+thigh span (cm)',np.round([m[:,4].min(),m[:,4].max(),m[:,6].min(),m[:,6].max()],2))
assert np.min(np.linalg.norm(q[0][:,:2]-q[1][:,:2],axis=1))>11.4,'feet crossing'
