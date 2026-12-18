"""Verify the reversible stroking schedule in the same native pawn and recorder.
The approach is a fixed test fixture; it is not proof of walking to the pitch.
"""
from pathlib import Path
import sys,json,csv,math,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='notch' and m['hw_lumen']==1 and m['body'] and m['rate']>=20 and not m['pending']
assert len(q)==m['frames'] and all(i['driver']=='input' and int(i['pending'])==0 for i in q)
assert {r['key'] for r in q}=={'Idle','E','W','S'}
assert [r['key'] for a,r in zip(q,q[1:]) if r['key']!='Idle' and r['key']!=a['key']]==list('EWSW')
track=np.array([[float(r[n])for n in ('x','y','z','eyex','eyey','eyez','pitch')]for r in q]);hz=m['rate']
z=track[:,2];idx=np.arange(len(z))/hz
assert np.all(np.isfinite(track)) and 3980<z[0]<3998 and z[-1]>4540 and z[-1]<4600
assert min(track[:,6])<-59 and max(track[:,6])>21
assert np.ptp(z[(idx>6.55)&(idx<7.35)])<.5
assert z[int(6.6*hz)]>z[int(9.7*hz)]+27
assert np.max(np.linalg.norm(np.diff(track[:,3:6],axis=0),axis=-1))<11.,'eye cut'
rows=list(csv.DictReader((p/'scramble.csv').open()));assert len(rows)==len(q)
assert rows[0]['face']=='-1' and rows[-1]['face']=='-1' and {int(i['face']) for i in rows}=={-1,0}
assert rows[-1]['belt']=='1' and rows[0]['belt']=='0'
active=[a for a in rows if a['face']=='0' and float(a['weight'])>.98];assert len(active)>hz*12
for role in ('left','right'):
    u=np.array([[float(a[role+k])for k in ('x','y','z','span','curl')] for a in active]);assert np.isfinite(u).all()
    reach=u[:,3];drift=np.linalg.norm(np.diff(u[:,:3],axis=0),axis=1);grip=u[:,4]<.0001
    pld=drift[grip[1:]&grip[:-1]]
    print(role,'wrist-to-shoulder range cm',np.round([min(reach),max(reach)],3),'planted samples',len(pld),'drift',max(pld))
    assert len(pld)>hz*4 and max(pld)<.14 and max(reach)<60.4 and min(reach)>9.
    assert max(drift)<10.3 and np.ptp(u[:,2])>491
print('Clip; reach; pause; downclimb; recover; top out, vertical gain cm',round(z[-1]-z[0],2))
