"""The last load transfer must leave three individual pressure marks in the
original sand, not replace the walking body or pop its eye on release."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());hz=m['rate']
def rows(name):return list(csv.DictReader((p/(name+'.csv')).open()))
q=rows('route');air=rows('wing');feet=rows('footing');assert len(q)==len(air)==len(feet)//2==m['frames']
start=next(i for i,r in enumerate(air) if r['phase']=='rollout');back=next(i for i in range(start,len(air))if air[i]['phase']=='foot')
steps=np.array([int(r['steps']) for r in q]);land=np.where(np.diff(steps)>0)[0]+1;hits=land[(land>=start)&(land<back)]
print('Landings and impressions',hits,m['prints']);assert len(hits)>=3 and m['prints']>=3,'no record of the flared landing on the sand'
get=lambda t,cols:np.array([[float(r[k])for k in cols]for r in t])
load=get(feet,('soft','seated','clearance','lift')).reshape(-1,2,4)
feet3=get(feet,'xyz').reshape(-1,2,3);v=get(q,('eyex','eyey','eyez'));at=get(q,'xyz')
assert (load[hits,:,1].max(1)>.65).all()
contact=load[start:back,:,1]>.8;assert contact.sum()>hz and (load[start:back,:,2][contact]<.24).all()
last=slice(back-int(hz*.31),back+3);delta=np.linalg.norm(np.diff(feet3[last],axis=0),axis=-1)
eye=np.linalg.norm(np.diff((v-at)[last],axis=0),axis=-1);print('Final handoff (cm): shoe, eye',delta.max(),eye.max())
assert delta.max()<1.25 and eye.max()<1.45,'pose cut on release'
assert np.all(load[last,:,1]>.9)
