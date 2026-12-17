"""Verify controlled first-person passage through woods, tide line and cliff reveal."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='ramble','no full ramble'
r=list(csv.DictReader((p/'route.csv').open()));assert len(r)==m['frames'] and all(i['driver']=='director' for i in r)
f=lambda k:np.array([float(i[k]) for i in r]);pos=np.array([f(i) for i in ('x','y','z')]).T
d=np.linalg.norm(np.diff(pos,axis=0),axis=1);pitch=f('pitch');yaw=f('yaw');z=f('z');fps=m['rate']
print('travel m, min/max height, min/max pitch and yaw',round(d.sum()/100,2),z.min(),z.max(),pitch.min(),pitch.max(),yaw.min(),yaw.max())
assert d.sum()>1250 and d.max()*fps<185 and z.max()>67 and z.min()<-2,'must reach shore and trees'
assert yaw.min()<-55 and yaw.max()>170 and pitch.min()<-76 and pitch.max()>8
assert np.max(np.abs(np.diff(yaw)))*fps<90 and np.max(np.abs(np.diff(pitch)))*fps<84
assert (z<-2).sum()>fps and (pitch<-72).sum()>fps and (abs(yaw-83)<15).sum()>fps*1.1
assert f('steps')[-1]>14 and f('pending').max()==0
print('Continuous contact walk; no camera teleports or missed landmarks')
