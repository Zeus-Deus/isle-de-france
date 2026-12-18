"""Check actual upper valve height and placement throughout the surface swim."""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'outfit.csv').open()));a=list(csv.DictReader((p/'launch.csv').open()));r=list(csv.DictReader((p/'route.csv').open()));s=list(csv.DictReader((p/'dive.csv').open()))
assert len(a)==len(q)==len(r)==len(s)
f=lambda k,u=q:np.asarray([float(i[k])for i in u]);v=lambda k,u=q:np.stack([f(k+x,u) for x in 'xyz'],1)
boat=Rotation.from_euler('ZYX',np.stack([f('yaw',a),-f('pitch',a),f('roll',a)],1));camera=Rotation.from_euler('ZYX',np.stack([f('yaw',r),-f('pitch',r),-f('roll',r)],1),degrees=True)
def pose(k):return np.stack([f(k+'_'+str(i))for i in range(12)],1).reshape(len(q),4,3)
body=pose('bottle');pivot=body[:,0]+np.einsum('tij,i->tj',body[:,1:],[-80.2,59.1,0.])
valve=boat.apply(pivot+np.einsum('tij,i->tj',body[:,1:],[-5.8,-11.5,91.7]))+v('',a)*100.
centre=boat.apply(pivot+np.einsum('tij,i->tj',body[:,1:],[.0,.0,56.]))+v('',a)*100.
tread=(f('equipped')>.5)&(f('swim',s)>.5)&(f('depth',s)<-.12)&(f('clear',s)>1.65);assert tread.sum()>80
surface=f('surface',s)[tread]*100.
peak=valve[tread,2]-surface;barrel=centre[tread,2]-surface
print('surface frames',sum(tread),'valve over local water cm',np.round(np.percentile(peak,[0,50,100]),2),'barrel',np.round(np.percentile(barrel,[0,50,100]),2))
assert np.max(peak)<30. and np.median(barrel)<-4.,'upright weight must sink back into the water when treading'
assert np.max(np.linalg.norm(v('shift'),axis=1))<28.,'regulator approaches its hose limit'
print('Cylinder sits in the water; inspect the actual cast and the shoulder clearance.')
