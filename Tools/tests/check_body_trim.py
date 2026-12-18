"""A powered swim should not cause the diver's waist to follow gaze like a rigid boom."""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
read=lambda k:list(csv.DictReader((p/(k+'.csv')).open()))
q,a,s,r=map(read,('outfit','launch','dive','route'));assert m['frames']==len(q)==len(s)==len(a)==len(r)
f=lambda k,u=q:np.asarray([float(i[k])for i in u]);v=lambda k,u:np.stack([f(k+x,u) for x in 'xyz'],1)
boat=Rotation.from_euler('ZYX',np.stack([f('yaw',a),-f('pitch',a),f('roll',a)],1))
b=np.stack([f('bottle_'+str(i))for i in range(12)],1).reshape(len(q),4,3)
# Test the extended carrier datum as well as positions on the part.
# The lowest point of the rolled boot is 19.9 cm above the hull datum.
# Measure here in the world, not in the rolling launch left behind.
active=(f('equipped')>.5)&(f('swim',s)>.5)
assert active.sum()>10*fps
near=active[1:]&active[:-1];delta=np.where(near)[0]
points=[[-80.2,59.1,z]for z in (0.,23.1,56.)]+[[-86.,47.6,91.7],[-70.876,59.1,19.9]]
peak=[]
for j,t in enumerate(points):
    p0=boat.apply(b[:,0]+np.einsum('tij,i->tj',b[:,1:],t))+v('',a)*100.
    speed=np.linalg.norm(np.diff(p0,axis=0),axis=-1)[near]*fps;peak.append(speed.max())
    print(j,'world peak cm/s %.2f f%d'%(speed.max(),delta[speed.argmax()]))
assert peak[0]<180. and max(peak[1:])<192.,'abrupt motion of the loaded carrier under thrust'
assert np.max(np.linalg.norm(v('shift',q),axis=1))<28.,'hose stretch is visible'
print('World-space datum, centre, LP joint and boot checked. Verify the close rail in the launch frame too.')
