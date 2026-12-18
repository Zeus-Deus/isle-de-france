"""In-engine attitude and timing, coupled paddles, reef clearance and actual player framing."""
from pathlib import Path
import sys,csv,json,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());fps=meta['rate']
assert (p/'life.csv').is_file(), 'no recorded positions of living animals'
with (p/'route.csv').open()as f:r=list(csv.DictReader(f))
with (p/'dive.csv').open()as f:d=list(csv.DictReader(f))
with (p/'life.csv').open()as f:s=list(csv.DictReader(f))
assert len(r)==len(d)==meta['frames'] and len(s)==len(r)*39
assert all(int(t['id'])==i%39 and int(t['frame'])==i//39 for i,t in enumerate(s))
col=lambda q,k:np.array([float(i[k])for i in q]);v=lambda q,k:np.stack([col(q,k+a)for a in 'xyz'],1)
loc=v(s,'').reshape(len(d),39,3)*.01;eye=v(r,'eye')*.01
show=col(s,'shown').reshape(len(d),39)>0
swim=(col(d,'wet')>0)&(np.linalg.norm(eye[:,:2]-[-422.,-580.],axis=1)<17.)
assert np.count_nonzero(swim)>fps*7 and show[swim].all() and np.isfinite(loc).all()
pose=Rotation.from_euler('ZYX',np.stack([col(r,'yaw'),-col(r,'pitch'),-col(r,'roll')],1),degrees=True)
xyz=np.einsum('tni,tij->tnj',loc-eye[:,None,:],pose.as_matrix());x,y,z=np.moveaxis(xyz,-1,0)
near=np.linalg.norm(xyz,axis=2);frame=(np.abs(y)<x*.84)&(np.abs(z)<x*.47)&(near<9.)&swim[:,None]
seconds=lambda f:round(float(f.sum())/fps,2)
print('swimmer under',seconds(swim),'s; projected pivot seconds turtle, school >=4, grazer',seconds(frame[:,-1]),seconds(frame[:,:30].sum(1)>=4),seconds(frame[:,30:38].any(1)))
assert seconds(frame[:,-1])>1.3 and seconds(frame[:,:30].sum(1)>=4)>1.
assert near[swim,-1].min()>1.1 and near[swim,:38].min()>.45
ix=np.flatnonzero(show[:,-1]);step=np.linalg.norm(np.diff(loc[ix],axis=0),axis=-1)*fps
print('translation speeds m/s',np.round(np.percentile(step,[50,95,100]),3))
assert np.max(step)<3.15 and np.max(step[:,-1])>.17
stroke=col(s,'stroke').reshape(len(d),39)[ix,-1];cycle=np.diff(stroke)%1.
print('turtle strokes',round(float(cycle.sum()),3),'active / still',np.count_nonzero(cycle>.001),np.count_nonzero(cycle<.001))
assert np.min(stroke)>=0. and np.max(stroke)<=1. and max(cycle)*fps<.30 and cycle.sum()>1.
# Parent transform inverse, derived from applied component coordinates.
for prefix,sign in [('port',-1),('starboard',1)]:
    v0=v(d,prefix)[ix];center=np.array([35.8,sign*17.6,-4.3]);assert np.max(abs(v0-center))<.002
    actual=np.array([col(d,prefix+'_'+str(j))for j in range(9)]).T.reshape(len(d),3,3)[ix]
    keys=np.array([[0,44,-20,17],[.1,1,-7,26],[.2,-53,7,23],[.3,-66,23,10],[.39,-61,34,2],[.49,-53,19,-9],[.58,-41,6,-13],[.72,4,-10,-11],[.86,43,-21,-8],[.93,45,-22,5],[1,44,-20,17.]])
    lift,aft,feather=[np.interp(stroke,keys[:,0],y)for y in keys.T[1:]]
    want=Rotation.from_euler('yxz',np.stack([feather,sign*lift,sign*aft],1),degrees=True).as_matrix().transpose(0,2,1)
    assert np.max(abs(actual-want))<.0003
print('39 distinct native mounts, turtle pivots and blade attitudes match. Review imagery for visibility and light.')
