"""One actual trip from the sand through the interface and back; no teleport or UI stand-in."""
from pathlib import Path
import sys,json,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);info=json.loads((p/'take.json').read_text());fps=info['rate']
assert info['route']=='firstswim' and (p/'dive.csv').is_file(), 'no recorded inlet passage'
r=list(csv.DictReader((p/'route.csv').open()));s=list(csv.DictReader((p/'dive.csv').open()))
assert len(r)==len(s)==info['frames'] and not info['pending'] and info['hw_lumen']
assert all(v['driver']=='input' and int(v['pending'])==0 and int(v['frame'])==i and int(s[i]['frame'])==i for i,v in enumerate(r))
f=lambda k,a=s:np.array([float(i[k]) for i in a]);vec=lambda a,k:np.stack([f(k+x,a)for x in 'xyz'],1)
eye=vec(r,'eye');body=vec(r,'');active=f('swim')>.5;wet=f('wet')>.5;phase=np.r_[0,np.diff(active.astype(int))];touch=np.flatnonzero(phase);edges=np.flatnonzero(np.diff(wet.astype(int)))+1
print('swim',touch,'waterline',edges,'max depth',f('depth').max(),'distance',f('travel').max(),'reserve min',f('reserve').min())
print('hand span',f('span').max(),'head to sleeve',f('head')[active].min()if active.any()else None,'mix',f('audio').max(),'min bed',f('clear')[active].min()if active.any()else None)
v=np.linalg.norm(np.diff(eye,axis=0),axis=-1)*fps
print('eye cm/s',np.round(np.percentile(v,[5,50,95,99,100]),1),'maximum at',v.argmax(),'steps',f('steps',r)[-1])
assert len(touch)==2 and len(edges)==2 and not active[0] and not active[-1] and np.count_nonzero(wet)>fps*4
assert all(0.<f('reserve')[i]<=1. for i in np.flatnonzero(active)) and min(f('reserve'))<.92
assert min(f('clear')[active])>.306 and max(f('depth'))>.44 and max(f('audio'))>.95 and f('audio')[-1]==0
assert np.min(f('hands')[active])==2 and f('span').max()<59.8 and f('head')[active].min()>14.
assert max(v)<239. and np.max(np.linalg.norm(np.diff(body[:,:2],axis=0),axis=1))*fps<200
assert (np.diff(f('steps',r))[active[1:]&active[:-1]]==0).all() and f('steps',r)[-1]>f('steps',r)[touch[-1]]
assert f('lens')[wet].min()==1. and f('lens')[-1]==0 and max(f('travel'))>12.
assert f('pitch',r)[wet].max()>50 and f('pitch',r)[wet].min()< -30.
for key,choice in [('air',np.flatnonzero(~active)),('surface',np.flatnonzero(active&~wet)),('dive',np.flatnonzero(wet))]:
 px=[]
 for i in choice[::max(1,len(choice)//9)]:
    with Image.open(p/('view_%05d.png'%i))as im: px.append(np.asarray(im.convert('RGB').resize((160,90)),dtype=float))
 a=np.stack(px);print(key,'median RGB',np.median(a,axis=(0,1,2)).round(2),'frame luma std',np.round(a.mean(3).std((1,2)),2))
 assert np.min(a.mean(3).std((1,2)))>8.
 if key=='dive':assert np.median(a[:,:,:,2])-np.median(a[:,:,:,0])>13
print('Embodied surface swim and immersion; natural return to walking.')
