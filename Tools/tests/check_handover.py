"""The arrival should start in the grove and release tour control without resetting the player."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='handover','no guided-to-play test'
starts=[i for i,row in enumerate(r) if row['key']=='P'];assert len(starts)==1
pos=np.array([[float(v['x']),float(v['y']),float(v['z'])] for v in r]);f=starts[0];assert np.linalg.norm(pos[0,:2]-np.array([-585,1155]))<.01
assert abs(float(r[0]['yaw'])+114)<.1 and np.linalg.norm(pos[f,:2]-pos[0,:2])>130
assert all(v['tour']=='1' for v in r[:f]) and all(v['tour']=='0' for v in r[f+2:]);assert max(np.linalg.norm(np.diff(pos,axis=0),axis=1))<185/m['rate']
assert any(v['key']=='W' for v in r[f:]) and np.linalg.norm(pos[-1,:2]-pos[f,:2])>90
print('Guided opening -> P -> keyboard control, continuous position.')
