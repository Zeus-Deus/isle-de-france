"""No teleport, duplicate tank or shortcut through the LP hose's inner arc."""
from pathlib import Path
import csv,sys,json,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());fps=meta['rate']
assert (p/'outfit.csv').is_file(),'missing applied launch equipment transforms'
q=list(csv.DictReader((p/'outfit.csv').open()));r=list(csv.DictReader((p/'route.csv').open()))
assert len(q)==len(r)==meta['frames'] and not meta['pending']
f=lambda k,a=q:np.array([float(i[k])for i in a]);vec=lambda k,a=q:np.stack([f(k+x,a)for x in 'xyz'],1)
assert all(int(t['frame'])==i and r[i]['driver']=='input' and int(r[i]['pending'])==0 for i,t in enumerate(q))
assert np.isfinite(np.array([list(row.values())for row in q],dtype=float)).all()
time=f('time');worn=f('equipped')>.5;mid=(time>.001)&(time<10.799);reach=(time>5.09)&(time<9.05)
assert time[0]==0. and time[-1]==0. and np.sum(worn)>fps*1. and mid.sum()>17*fps and reach.sum()>6.2*fps
assert np.sum(np.diff(worn.astype(int))!=0)==2
assert np.max(np.abs(np.diff(time)))*fps<1.19
assert np.min(f('loaded')[reach])==1 and np.max(f('reach')[mid])<60. and np.min(f('head')[mid])>11.
assert not np.any(f('motor')[time>0])
for which in ('bottle','reg','mask','grip'):
    a=np.stack([f(which+'_'+str(i))for i in range(12)],1).reshape(len(q),4,3)
    selected=reach if which=='grip' else np.ones(len(q),dtype=bool)
    assert np.max(abs(np.linalg.det(a[selected,1:])-1.))<.0002,which
    if which=='bottle':
        axis=np.einsum('tij,i->tj',a[:,1:],[-80.2,59.1,0.])+a[:,0]
        hold=np.einsum('tij,i->tj',a[:,1:],[0.,-7.,103.])+axis
        assert np.max(abs(a[[0,-1],0]))<.01 and np.max(abs(a[[0,-1],1:]-np.eye(3)))<.001
        assert np.ptp(axis[:,2])>74 and np.ptp(axis[:,1])>76
    if which=='reg':
        arc=(time>=7.49)&(time<=8.4)
        phases=np.split(np.flatnonzero(arc),np.where(np.diff(np.flatnonzero(arc))>1)[0]+1)
        assert len(phases)==2
        for seg,direction in zip(phases,[-1.,1.]):
            rot=Rotation.from_matrix(a[seg,1:].transpose(0,2,1));angle=np.rad2deg(np.unwrap(rot.as_euler('xyz')[:,0]));amount=(angle[-1]-angle[0])*direction
            print('regulator arc',len(seg),round(amount,2));assert 249.<amount<258.
        expected=axis+np.array([-5.8,-11.5,91.7]);assert np.max(abs(a[reach,0]-expected[reach]))<.025
    if which=='mask':
        assert np.max(abs(a[[0,-1],0]-[-80.2,38.7,78.]))<.02
        assert np.ptp(a[:,0,2])>=98.4 and np.max(abs(a[(time>.78)&(time<1.26),0,:2]-[-80.2,38.7]))<.01
    if which=='grip':
        finger=np.einsum('tij,i->tj',a[:,1:],[3.4,0.,7.7])+a[:,0]
        gap=np.linalg.norm(hold-finger,axis=1)[reach]
        assert np.max(gap)<.12
speed=np.linalg.norm(np.diff(vec('eye',r),axis=0),axis=-1)*fps
print('seconds worn',round(worn.sum()/fps,2),'handle maximum cm',gap.max(),'forearm margin',min(f('head')[mid]),'arm span',max(f('reach')[mid]),'eye peak cm/s',speed.max(),'frame',speed.argmax())
assert max(speed)<245.
print('Full rack, mask, long regulator arc, calibrated loaded grasp, return and stow.')
