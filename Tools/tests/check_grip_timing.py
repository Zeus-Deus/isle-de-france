"""Physical catch and sightline checks for the real seated transfer, not the prewarm."""
from pathlib import Path
import sys, csv, numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'launch.csv').open()));r=list(csv.DictReader((p/'route.csv').open()))
val=lambda z,k:np.asarray([float(x[k])for x in z]);at=lambda z,k:np.stack([val(z,k+a)for a in 'xyz'],1)
boat=Rotation.from_euler('ZYX',np.stack([val(q,'yaw'),-val(q,'pitch'),val(q,'roll')],1));camera=Rotation.from_euler('ZYX',np.stack([val(r,'yaw'),-val(r,'pitch'),-val(r,'roll')],1),degrees=True)
shift=at(q,'')*100-at(r,'eye');focal=1./np.tan(np.deg2rad(val(q,'lens')*.5));problems=[]
for j,k in enumerate(('left','right')):
 # Centre of the loaded rail, not the extended tips below the handle.
 rel=camera.inv().apply(shift+boat.apply(np.array([-52.+(1-2*j)*27.2,-109.,92.0])))
 x,y,z=rel.T;u=.5+focal*.5*y/np.maximum(.05,x);v=.5-focal*(8./9.)*z/np.maximum(.05,x)
 frame=np.flatnonzero(val(q,k+'_rail')>.5);t=frame[0];visible=(x>0.)&(u>.03)&(u<.97)&(v>.02)&(v<.98)
 print(k,'takes weight',t,'centred at',np.round([u[t],v[t]],2),'visible contacts',np.count_nonzero(visible[frame]),'first',frame[visible[frame]][0] if visible[frame].any()else None)
 if not visible[t:t+3].any():problems+=['grip outside on '+k]
 if k+'_flex' not in q[0]:problems+=['no moving knuckle on '+k];continue
 tab=val(q,k+'_tab');finger=val(q,k+'_flex');moving=(tab>0)&(tab<1)
 print(k,'uncurl on lip',finger[moving].min(),finger[moving].max())
 if np.ptp(finger[moving])<.24 or finger.min()<.15 or finger.max()>.93:problems+=['no load response '+k]
assert not problems,problems
