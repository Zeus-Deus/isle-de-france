"""Check that simulated hardware delta units pass through the same stream
as regular mouse controls and release cleanly. The recorder sends a fixed
number of events independent of game input sensitivity, not a camera override.
"""
from pathlib import Path
import sys,csv,json,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());rr=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='inspect' and all(r['driver']=='input'for r in rr),'no analog mouse input test'
pose=np.array([[float(r['yaw']),float(r['pitch'])]for r in rr]);T=np.arange(len(rr))/m['rate']
start=np.median(pose[T<.25],axis=0);hold=np.median(pose[(T>4.5)&(T<6.2)],axis=0);end=np.median(pose[T>9.37],axis=0)
print('Mouse/keyboard approach: start, inspect and end in degrees',np.round([start,hold,end],3))
assert np.max(np.abs(start-[-8,-11]))<1.
assert np.max(np.abs(hold-[-8,-63]))<1.25, 'mouse delta does not reach the ground'
assert np.max(np.abs(end-[-80,-11]))<1.25, 'turn rate is not the intended 0.105 deg per horizontal count'
assert np.max(np.abs(np.diff(pose,axis=0)),axis=0).max()*m['rate']<80.,'spurious mouse step'
assert np.ptp(pose[T>9.37],axis=0).max()<.31,'axis stuck after movement'
