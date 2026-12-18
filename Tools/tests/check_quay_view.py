"""A look at floor tiles alone is not a look at the boots.
Use the actual view and both worn-sole transforms, not the planned pitch.
The projection guard tests framing; review occlusion in the player images.
"""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate'];w,h=m['w'],m['h']
assert m['route']=='tideline' and not m['pending']
def read(name):
    with (p/(name+'.csv')).open()as f:rows=list(csv.DictReader(f))
    assert len(rows)==m['frames'] and all(i==int(q['frame'])for i,q in enumerate(rows));return rows
r,g,d,b=map(read,('route','gate','dive','launch'))
seen=[];pitches=[];bounds=[];leads=[]
for i,j in enumerate(g):
    if j['stage']!='7' or j['stand']!='1' or j['back']!='0':continue
    body=d[i];v=r[i];pitch=float(v['pitch']);pitches.append(pitch)
    assert j['left_sole']==j['right_sole']=='1' and j['loose_fins']=='2' and body['fins']=='0'
    eye=np.array([float(v['eye'+k]) for k in 'xyz'])
    view=Rotation.from_euler('ZYX',[float(v['yaw']),-pitch,-float(v['roll'])],degrees=True)
    focal=.5*w/np.tan(np.deg2rad(float(b[i]['lens']))*.5)
    soles=np.array([[float(body[foot+'shoe_'+str(n)])for n in range(12)]for foot in 'lr']).reshape(2,4,3)
    # A perfectly framed boot may still be entirely behind the hem.
    # Reconstruct the supporting hip from the two actual thigh sockets.
    # In the deep bow the shoulder must carry the eye forward, as on
    # the sand, rather than only turning above a stationary waistband.
    if pitch< -80.:
        thigh=np.array([[float(body[foot+'thigh_'+str(n)])for n in range(12)]for foot in 'lr']).reshape(2,4,3)
        sockets=thigh[:,0]+93.*thigh[:,3];across=sockets[1]-sockets[0]
        assert abs(np.linalg.norm(across)-20.2)<.01
        ahead=np.cross(across,[0.,0.,1.]);ahead/=np.linalg.norm(ahead)
        leads.append(np.dot(eye-sockets.mean(0),ahead))
    # Shoe coordinates in cm. Keep the instep and forward part of both toe caps.
    loc=np.array([[1.,0.,0.,7.],[1.,14.,0.,4.]])
    projected=view.inv().apply((loc@soles-eye).reshape(-1,3))
    if np.min(projected[:,0])<=0.:continue
    uv=projected[:,1:]*np.array([focal/w,-focal/h])/projected[:,:1]+.5
    if np.all((uv>.055)&(uv<.945)):
        seen.append(i);bounds.append(uv)
print('Landing pitch',min(pitches),'both boots in frame',len(seen),'views')
assert len(seen)>=fps and max(len(a)for a in np.split(np.array(seen),np.flatnonzero(np.diff(seen)>1)+1))>=fps,'no sustained first-person view of both boots'
print('Inspect',seen[0],seen[-1],'including lower edge and real occlusion; UV bounds',np.round(np.min(bounds,axis=(0,1)),3),np.round(np.max(bounds,axis=(0,1)),3))
assert len(leads)>=fps*.75
print('Deep bow: forward reach from hip, cm',round(min(leads),2),round(max(leads),2))
assert 25.<min(leads)<=max(leads)<30.,'waistband occludes the insteps or the body has left the player'
