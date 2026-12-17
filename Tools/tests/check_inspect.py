"""The observation at the wrack strand must be reachable by the real input
path. No director cut, forced camera teleport, special lens or moving the props.
"""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());rr=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='inspect' and m['frames']>=9*m['rate'], 'no approach and crouch at the driftwood'
assert len(rr)==m['frames'] and all(i['driver']=='input' and int(i['pending'])==0 for i in rr)
a=np.array([[float(r[k])for k in 'x y z eyex eyey eyez yaw pitch height steps'.split()]for r in rr])
xy=a[:,:2];h=a[:,5]-a[:,2];T=np.arange(len(a))/m['rate'];hold=(T>=4.45)&(T<=6.4);rrkeys={r['key']for r in rr}
assert {'W','C','Idle'}<=rrkeys and not any(int(i['tour'])for i in rr)
assert np.ptp(xy[:,0])>165. and np.max(np.linalg.norm(np.diff(xy,axis=0),axis=1))<157./m['rate']
assert np.ptp(a[:,9])>1
# The existing, surveyed branch is centred at (-56,455) cm. At its
# closest, measure focus from the recorded eye and camera, not the root.
centre=np.array([-56.,455.]);offset=centre-a[hold,3:5];angle=np.deg2rad(a[hold,6]);pitch=np.deg2rad(a[hold,7]);ahead=np.c_[np.cos(angle),np.sin(angle)]
forward=np.sum(offset*ahead,axis=1);side=np.abs(np.sum(offset*ahead[:,::-1]*[1.,-1.],axis=1));aim=forward-h[hold]/np.tan(-pitch)
print('Crouched eye (cm), aim error fore/side cm',np.round([np.median(h[hold]),np.median(aim),np.median(side)],2))
assert 96<np.min(h[hold]) and np.max(h[hold])<112 and np.ptp(xy[hold],axis=0).max()<.8
assert np.max(np.abs(aim))<17 and np.max(side)<12 and np.median(pitch)<-1.01,'camera not actually on the catch'
assert h[0]>151 and h[-1]>151 and a[-1,7]>-29. and np.ptp(a[:,6])>41.
assert max(abs(np.diff(h)))<21 and np.max(np.abs(np.diff(a[:,7])))<83./m['rate']
print('Native approach, C crouch, driftwood hold, stand and turn')
