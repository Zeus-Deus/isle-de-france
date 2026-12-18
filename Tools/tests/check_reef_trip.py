"""One actual round trip, in one pawn. No phantom shore at the ladder."""
from pathlib import Path
import sys,csv,json,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from check_dive_hands import grasp
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
assert m['route']=='reeftrip' and (p/'dive.csv').is_file() and (p/'outfit.csv').is_file(),'no actual offshore entry'
rows=lambda key:list(csv.DictReader((p/(key+'.csv')).open()))
r,s,g,a=[rows(key)for key in ('route','dive','outfit','launch')]
assert len(r)==len(s)==len(g)==len(a)==m['frames'] and not m['pending'] and m['hw_lumen']
assert all(v['driver']=='input' and int(v['pending'])==0 and int(v['frame'])==i and int(g[i]['frame'])==int(s[i]['frame'])==int(a[i]['frame'])==i for i,v in enumerate(r))
f=lambda k,u=s:np.asarray([float(i[k])for i in u]);v=lambda k,u=s:np.stack([f(k+x,u) for x in 'xyz'],1)
wet=f('wet')>.5;afloat=f('swim')>.5;worn=f('equipped',g)>.5;entry=np.flatnonzero(np.diff(afloat.astype(int)))+1
sequence=[(row['phase'],j)for j,row in enumerate(a)if not j or a[j-1]['phase']!=row['phase']];print('launch',sequence,'swim',entry)
assert [name for name,i in sequence]==['deck','overboard','swim','boarding','deck'] and len(entry)==2
out,back=entry;assert np.sum(wet)>fps*12 and not wet[0] and not wet[-1] and worn[afloat].all() and not worn[0] and not worn[-1]
assert np.all(f('fins')[afloat]==1) and not f('fins')[~afloat].any()
mounted,loaded=grasp(p,s)
assert np.array_equal(f('scull')>0,afloat&~np.array(loaded))
if any(loaded):
    assert np.array_equal(afloat,mounted)
    assert any(v['key']=='N' and wet[i] for i,v in enumerate(r))
assert np.max(f('motor',g))==0. and np.max(np.abs(f('revs',a)))==0. and np.max(f('speed',a))==0.
assert not np.any(f('contact',a)) and np.min(f('clear',a))>1.2
assert f('audio')[wet].max()>.95 and f('audio')[-1]==0. and f('lens')[wet].min()==1.
assert np.all(np.diff(f('reserve')[afloat])<.00001) and f('reserve')[afloat].min()<.99 and f('reserve')[afloat].min()>.76
assert f('depth').max()>2. and np.min(f('clear')[afloat])>.325 and f('travel').max()>19.
assert max(abs(np.diff(f('steps',r)[afloat])))==0
assert np.max(f('span')[afloat])<59.8 and np.min(f('head')[afloat])>11.
eye=v('eye',r);distance=np.linalg.norm(eye[:,:2]*.01-[-422.,-580.],axis=1);speed=fps*np.linalg.norm(np.diff(eye,axis=0),axis=-1)
print('closest to station',distance.min(),'wet',round(wet.sum()/fps,3),'peak eye cm/s',speed.max(),'at',speed.argmax(),'clearance',f('clear')[afloat].min(),'reserve',f('reserve')[afloat].min(),'maximum depth',f('depth').max(),'distance',f('travel').max())
assert min(distance)<.98 and speed.max()<239.
for left,right in ((sequence[1][1],out),(back,sequence[4][1])):
 assert np.min(f('tread',a)[left:right])<.2 and np.max(f('tread',a)[left:right])>9.75
 for side in ('left','right'): assert np.sum(f(side+'_rail',a)[left:right]>.5)>fps*.45
assert np.all(f('rider',a)[afloat]==0) and f('rider',a)[-1]==1 and f('time',g)[-1]==0.
print('Entry and return from open water on the same boat, cylinder and camera.')
