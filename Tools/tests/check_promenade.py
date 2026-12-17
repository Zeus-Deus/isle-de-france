"""A complete turn while walking at head height, without a switch to an aerial or orbit camera."""
from pathlib import Path
import sys, csv, json, numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='promenade', 'missing stand-height round trip'
rows=list(csv.DictReader((p/'route.csv').open()));a=np.array([[float(r[k]) for k in ('x','y','z','yaw','pitch','height','roll','steps','world')] for r in rows]);dt=1/m['rate']
speed=np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1)*.01/dt
arc=np.diff(np.unwrap(np.deg2rad(a[:,3])))*180/np.pi
print('360° sweep, total path, peak angular speed, peak step speed:',np.round([arc.sum(),speed.sum()*dt,np.max(abs(arc))/dt,speed.max()],2))
assert abs(arc.sum()-360.)<1. and speed.max()<1.66 and np.max(abs(arc))/dt<38. and np.min(arc)/dt> -5.
assert speed.sum()*dt>6 and abs(a[0,5]-159)<.01 and np.ptp(a[:,5])<.1 and np.max(abs(a[:,6]))<2.
assert np.linalg.norm(a[-1,:2]-a[0,:2])<19 and a[-1,7]>8 and m['prints']>=4
