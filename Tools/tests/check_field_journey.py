"""Read the continuous external spectator record. A post-hoc save cannot prove a journey."""
from pathlib import Path
import sys,json,hashlib,math,statistics
from PIL import Image,ImageStat
p=Path(sys.argv[1]);q=[json.loads(line)for line in(p/'trip.jsonl').read_text().splitlines()];assert len(q)>1600
at=lambda q:[q['self'][k] for k in 'xyz'];delta=[];exposures=[];pictures=[];turns=[];agencies=set();changed=[]
for i,r in enumerate(q):
 assert r['rendering'] and not r['pending'] and 'lease' not in r
 agencies.add(r['driver'])
 if i:
  old=q[i-1];dt=r['time']-old['time'];assert dt>0 and r['tick']>=old['tick'] and r['observations']>=old['observations']
  diff=math.dist(at(r),at(old));delta.append(dt);assert diff<400*(dt+.26),(i,diff,dt)
  if r['observations']!=old['observations']:
   assert old['steady'] and r['observations']==old['observations']+1
   exposures.append((old['station'],round(old['progress'],2),r['steps'],round(r['time'],2)))
  if r['rope']!=old['rope']:turns.append((r['rope'],round(r['progress'],1)))
  if old['ui']['menu']!=r['ui']['menu']:changed.append([r['page'],round(r['time'],2)])
 if 'view' not in r:continue
 f=p/(r['view']+'.jpg');assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
 with Image.open(f)as image:
  image.load();assert image.size==(1440,810) and ImageStat.Stat(image.convert('L')).stddev[0]>7
 pictures.append(r)
assert agencies=={'agent'} and len(pictures)>120 and all(a['frame']<b['frame'] for a,b in zip(pictures,pictures[1:]))
assert q[0]['observations']==0 and math.dist(at(q[0]),[-585,1155,98.42])<.25
assert q[-1]['observations']==2 and q[-1]['progress']>1306.5 and q[-1]['belt']
assert len(turns)==12 and [a[0]for a in exposures]==['shore','upper'] and exposures[0][1]<1. and exposures[1][1]>1306.5
assert {r['page'] for r in pictures}=={0,1,2,3,4} and {'shore','upper'}<=set(r['station']for r in pictures)
print('Continuous samples / decoded views',len(q),len(pictures),'duration',round(q[-1]['time'],2),'max interval',round(max(delta),2),'steps',q[-1]['steps'])
print('Press, arc m, steps, seconds',exposures,'line changes',turns,'book',changed)
