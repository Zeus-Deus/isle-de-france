"""Bound the interaction of user input and sun. Shadows must follow a warm
western solar elevation independently of the precomputed canopy data."""
import json,csv,sys,numpy as np
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());data=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='exposure' and all(v['driver']=='input' for v in data),'no bracket and pause test'
r=m['rate'];a=np.asarray([float(v['sun']) for v in data]);assert len(a)>=7.3*r
print('Solar path:',a[::r],a[-1]);assert a[2*r]<a[0]-5 and a[5*r]>a[0]+1
assert np.ptp(a[5*r:6*r])==0 and a[-1]<a[6*r]-.002
assert 'T' in [v['key'] for v in data];assert m['gi_active'] and m['scene_capture']==0
