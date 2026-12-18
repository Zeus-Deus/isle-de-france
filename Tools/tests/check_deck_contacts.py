"""A crew must plant shoes on separate tracks, keep a safe eye distance and actually part the surface."""
from pathlib import Path
import sys, csv, json, numpy as np
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());fps=meta['rate']
assert meta['route']=='coasting'
load=lambda k:list(csv.DictReader((p/(k+'.csv')).open()))
q=load('launch');r=load('route');f=load('footing');n=meta['frames'];assert len(q)==len(r)==n and len(f)==2*n
col=lambda a,k:np.array([float(i[k]) for i in a]);vec=lambda a,k:np.stack([col(a,k+v)for v in 'xyz'],1)
d=np.linalg.norm(vec(f,'').reshape(n,2,3)[:,0,:2]-vec(f,'').reshape(n,2,3)[:,1,:2],axis=1)
deck=np.array([i['phase'] in ('deck','helm','start','stop') for i in q]);ladder=np.array([i['phase'] in ('boarding','ashore')for i in q]);assert ladder.sum()>fps*4 and deck.sum()>fps*4
head=col(q,'head');print('deck toes nearest',d[deck].min(),'at',d.argmin(),'eye clearance',head.min(),'at',head.argmin())
errors=[]
if not d[deck].min()>14.:errors+=['ankles cross']
if not head.min()>13.9:errors+=['elbow in lens']
for j,k in enumerate(['l','r']):
 sole=vec(q,k);flat=(col(f[j::2],'swing')==0)&deck
 locked=flat[1:]&flat[:-1];travel=np.linalg.norm(np.diff(sole,axis=0),axis=-1)
 print(k,'sole slip cm',travel[locked].max(),'swing cm/s',travel[deck[1:]&deck[:-1]].max()*fps)
 if travel[locked].max()>.02 or np.abs(sole[flat,2]-16.5).max()>.02:errors+=['bad support '+k]
 if travel[deck[1:]&deck[:-1]].max()*fps>414.:errors+=['snapped '+k]
if not (meta['wave_ticks']>220 and meta['wave_uploads']>60 and meta['wave_clamps']==0 and .08<meta['wave_peak_cm']<6.4):errors+=['lost wading wake']
if 'press_z' not in f[0]:errors+=['no leg pressure telemetry']
else:
 depth=col(f,'surface')-col(f,'z');wading=(depth>63)&np.repeat([i['phase']=='foot'for i in q],2)
 assert wading.sum()>fps*2
 drift=np.linalg.norm(vec(f,'press_')[:,:2]-vec(f,'')[:,:2],axis=1);act=col(f,'surface')-col(f,'press_z');print('leg displacement cm at depth',np.percentile(drift[wading],[5,50,95]),'draft cm',np.percentile(act[wading],[5,50,95]))
 if not (np.median(drift[wading])>2. and np.min(act[wading])>12 and np.max(act[wading])<50.):errors+=['pressure below the free surface']
assert not errors,errors
