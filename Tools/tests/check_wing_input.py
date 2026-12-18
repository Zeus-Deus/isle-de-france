"""Photographic evidence, frame control and the body must meet on one air run."""
from pathlib import Path
import sys,json,numpy as np,csv,math
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());hz=meta['rate']
assert meta['route']=='downwind' and meta['hw_lumen'] and meta['body'],'no native wing sequence'
load=lambda name:list(csv.DictReader((p/(name+'.csv')).open()))
motion=load('route');air=load('wing');assert len(air)==len(motion)==meta['frames'] and hz>=18
assert all(r['driver']=='input' and r['pending']=='0' for r in motion)
column=lambda table,k:np.array([float(r[k])for r in table]);m=lambda k:column(motion,k);w=lambda k:column(air,k)
assert np.all(m('frame')==w('frame')) and (w('observations')==2).all() and w('active')[0]==0
changes=[r['phase'] for j,r in enumerate(air)if j==0 or air[j-1]['phase']!=r['phase']];print('Pilot sequence',changes)
assert changes[:4]==['foot','fit','ready','free']
assert min(m('z'))<23900 and np.ptp(m('z'))>570 and set(r['key'] for r in motion)>={'E','W','Idle'}
assert w('run').max()>.95
start=next(j for j,r in enumerate(air)if r['phase']=='free');f=np.array([r['phase']=='free'for r in air]);
assert np.max(np.abs(w('time')[f]-np.arange(f.sum())/hz))<.003
assert np.hypot(m('x')[start]+15345,m('y')[start]-79450)<2. and abs(m('z')[start]-24619)<6
assert np.all(w('sail')[f]) and np.all(w('belt')[f]) and np.max(w('error')[f])<.15
assert np.max(w('reach')[f])<60.2 and np.min(w('reach')[f])>11.
assert np.ptp(m('steps')[f])==0 and w('distance')[f][-1]>97.
assert np.min(m('pitch')[f])<-58 and np.max(m('pitch')[f])>62
xyz=lambda names:np.array([m(k) for k in names]).T
vertical=m('z')[f];assert np.max(np.diff(vertical))<.15
jumps=np.linalg.norm(np.diff(xyz(('x','y','z')),axis=0),axis=-1)*hz*.01
eye=np.linalg.norm(np.diff(xyz(('eyex','eyey','eyez')),axis=0),axis=-1)*hz*.01
head=np.degrees(np.unwrap(np.radians(m('yaw'))));body=np.degrees(np.unwrap(np.radians(w('heading'))))
print('Takeoff',start,'flight m',w('distance')[f][-1],'max body and eye m/s',jumps.max(),eye.max(),'independent head yaw',np.ptp((head-body)[f]))
assert jumps.max()<18 and eye.max()<21 and np.ptp((head-body)[f])>38
assert np.max(np.abs(m('roll')))<26 and m('steps')[start]-m('steps')[0]>=3
if len(f)>hz*180:
 assert changes==['foot','fit','ready','free','rollout','foot'] and w('flare').max()>.92
 assert np.hypot(m('x')[-1]-4165.,m('y')[-1]-330.)<535 and abs(m('z')[-1])<68 and not w('sail')[-1]
 assert m('steps')[-1]-m('steps')[f][-1]>=3 and abs(m('height')[-1]-159.)<2.
 print('Complete return to planted steps',m('x')[-1],m('y')[-1],m('z')[-1])
