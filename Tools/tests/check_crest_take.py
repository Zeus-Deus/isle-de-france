"""At sea the last half-step is supported by the passing wave, not chart zero."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
assert m['route'] in ('reeftrip','tideline')
read=lambda k:list(csv.DictReader((p/(k+'.csv')).open()))
view,dive,load,feet=map(read,('route','dive','gate' if m['route']=='tideline' else 'outfit','footing'))
assert len(view)==len(dive)==len(load)==len(feet)//2==m['frames']
a=lambda k,q:np.array([float(i[k])for i in q])
swim=a('swim',dive)>.5
entry,back=np.flatnonzero(swim[:-1]!=swim[1:])+1
z=a('eyez',view);surface=a('surface',dive);wet=a('wet',dive)>.5
v=np.stack([a('eye'+k,view)for k in 'xyz'],1);speed=np.linalg.norm(np.diff(v,axis=0),axis=1)*fps
print('Ladder to float / float to ladder',entry,back,'changes in cm/s',speed[[entry-1,back-1]])
assert not wet[entry] and abs(z[entry]-surface[entry]*100.-16.2)<.15 and not wet[back-1]
assert speed[entry-1]<150. and speed[back-1]<150.
assert max(speed[entry-10:entry+10])<245. and max(speed[back-10:back+10])<245.
reach=a('span',feet);print('maximum reach',reach.max(),'f',reach.argmax()//2)
assert reach.max()<82.85 and reach.min()>31.,'ankle beyond reach while landing'
print('No single-frame false immersion or discontinuity at either transfer.')
