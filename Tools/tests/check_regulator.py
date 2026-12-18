"""An angle passing the hose over the shoulder is not proof of bite registration."""
from pathlib import Path
import sys,csv,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'outfit.csv').open()));a=list(csv.DictReader((p/'launch.csv').open()));r=list(csv.DictReader((p/'route.csv').open()));assert len(q)==len(r)==len(a)
f=lambda k,u=q:np.asarray([float(i[k])for i in u]);v=lambda k,u=q:np.stack([f(k+x,u) for x in 'xyz'],1)
boat=Rotation.from_euler('ZYX',np.stack([f('yaw',a),-f('pitch',a),f('roll',a)],1));camera=Rotation.from_euler('ZYX',np.stack([f('yaw',r),-f('pitch',r),-f('roll',r)],1),degrees=True)
worn=f('equipped')>.5; t=f('time'); assert worn.any()
def pose(k):return np.stack([f(k+'_'+str(i))for i in range(12)],1).reshape(len(q),4,3)
reg=pose('reg');eye=v('eye',r);mouth=reg[:,0]+np.einsum('tij,i->tj',reg[:,1:],[5.8,53.5,2.2]);seen=camera.inv().apply(boat.apply(mouth)+v('',a)*100.-eye)
steps=np.flatnonzero(worn);offset=np.linalg.norm(seen[steps]-[-.5,0.,-8.8],axis=1)
print('bite gap in worn eye frame, median/worst',np.round(np.percentile(offset,[50,100]),3),steps[offset.argmax()])
# Head motion affects the mouth end, not the fixed LP union or the entire cylinder.
assert max(offset)<.34,'regulator swings through sightline when turning the head'
b=pose('bottle');pivot=b[:,0]+np.einsum('tij,i->tj',b[:,1:],[-80.2,59.1,0.]);delta=np.linalg.norm(np.diff(pivot,axis=0),axis=-1)
print('largest cylinder step',delta.max(),delta.argmax());assert delta.max()<7.5
assert 'exhaust' in q[0] and np.max(f('exhaust')[worn])==0,'opaque near eye regulator mesh blocks the wearer'
fixed=pivot+np.einsum('tij,i->tj',b[:,1:],[-5.8,-11.5,91.7]);corrected=reg[:,0]+v('shift')
assert np.max(np.linalg.norm(fixed-corrected,axis=1))<.001,'hose comes off the fixed union'
assert np.max(np.linalg.norm(v('shift'),axis=1))<28.,'hose stretch is visible'
indices=np.flatnonzero(np.maximum(t[1:],t[:-1])>0.);peak=np.max(np.abs(np.diff(f('pitch',r)))[indices]);print('max loaded look step',peak);assert peak<8.5
