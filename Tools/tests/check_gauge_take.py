"""Read the physical hands and torch from their applied transforms, not input or UI flags."""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).parent))
from check_dive_hands import grasp
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
assert (p/'gauge.csv').is_file(), 'no mounted pressure or beam trace'
read=lambda f:list(csv.DictReader((p/(f+'.csv')).open()));q=read('gauge');s=read('dive');r=read('route');a=read('launch')
assert len(q)==len(s)==len(r)==m['frames'] and all(int(row['frame'])==i for i,row in enumerate(q))
mounted,loaded=grasp(p,s);assert any(loaded) and sum(mounted)>sum(loaded)
f=lambda k,u=q:np.asarray([float(t[k])for t in u]);v=lambda k,u=q:np.stack([f(k+x,u) for x in 'xyz'],1)
take=f('swim',s)>.5; wet=f('wet',s)>.5; arm=f('wrist')>.5; level=f('read'); torch=f('torch')>.5; glow=f('power');lit=glow>.85;inspect=level>.96
assert np.array_equal(take,arm) and not torch[~take].any() and not lit[~take].any()
assert sum(inspect&wet)>1.4*fps and sum(lit&wet)>fps*2.35 and sum(wet&~lit)>fps*2.35
assert not lit[0] and not lit[-1] and np.max(np.abs(np.diff(level)))<.24
assert np.min(f('lumens')[lit])>700. and f('lumens')[~take].max()==0.
assert max(abs(f('gas')[take]-f('reserve',s)[take]))<.001
pressure=np.maximum(0.,f('depth',s))
if m['route']=='tideline':
    gate=read('gate');assert len(gate)==len(q) and all(int(row['frame'])==i for i,row in enumerate(gate))
    # In the lock the physical needle reads pressure, not world datum.
    # The strength above is for full-power, open-water observations only.
    inside=f('inside',gate)>.5;head=f('head',gate)
    pressure=np.where(inside,f('pressure',gate),pressure)
    assert sum(inspect&inside&wet&(head>.07)&(head<.93))>1.3*fps
    assert sum(inspect&inside&~wet)>fps and sum(inspect&~inside&wet)>fps
    assert np.min(f('lumens')[inside])>60 and np.max(f('lumens')[inside&(f('x',gate)>8.5)])<365
    assert np.max(f('bend')[f('beam_on')>.5])<42.
assert np.max(np.abs(f('metres')[take]-pressure[take]))<.35
angular=lambda a:abs((a+180.)%360.-180.)
err=angular(f('minute')-(125.-5.*f('metres')))[take];short=angular(f('short')-(116.+128.*f('gas')))[take]
assert err.max()<.06 and short.max()<.06
assert np.max(f('palm_gap')[lit])<.08 and np.max(f('mount')[take])<.02 and np.max(f('light_gap')[lit])<.06
assert np.max(f('bend')[lit])<42.
# Camera, never level player heading. Find image centre and visible dial width.
cam=Rotation.from_euler('ZYX',np.stack([f('yaw',r),-f('pitch',r),-f('roll',r)],1),degrees=True)
c=cam.inv().apply(v('dial')-v('eye',r));axis=cam.inv().apply(v('normal'));x,y,z=c.T
cosine=-(c*axis).sum(1)/np.maximum(.1,np.linalg.norm(c,axis=1));scale=.5/np.tan(np.deg2rad(f('lens',a))*.5)
uv=np.stack([.5+scale*y/np.maximum(x,.05),.5-scale*z/np.maximum(.05,x)*m['w']/m['h']],1)
size=scale*6./np.maximum(x,.05)*m['w']
print('checked',inspect.sum(),'frames cos',np.round(np.percentile(cosine[inspect],[0,50]),3),'dial px',np.round(np.percentile(size[inspect],[0,50]),1),'uv limits',np.round(uv[inspect].min(0),3),np.round(uv[inspect].max(0),3),'bend',max(f('bend')[lit]))
assert np.min(cosine[inspect])>.83 and size[inspect].min()>96. and np.max(abs(uv[inspect]-.5))<.32
assert np.max(f('span',s)[take])<60. and np.min(f('head',s)[take])>11.
print('Two moving pointers registered; lit beam seconds',round(lit.sum()/fps,2),'compare the image for readability and illuminated rock.')
