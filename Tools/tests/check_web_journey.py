"""Real browser-route tests have their own acceptance. Slow no-player idle isn't game pacing."""
from pathlib import Path
import sys,math,json,statistics
from PIL import Image,ImageStat
p=Path(sys.argv[1]);e=json.loads((p/'measure.json').read_text());q=dict(e);assert len(q)==len(e)
rows=[json.loads(r)for r in (p/'path.jsonl').read_text().splitlines()];assert len(rows)>1450
states={r['driver']for r in rows};assert states=={'human','agent'}
assert rows[-1]['driver']=='agent' and not rows[-1]['goal'] and not rows[-1]['pending']
assert q['coast']['observations']==0 and q['coast']['self']=={'x':-585,'y':1155,'z':q['coast']['self']['z']}
assert abs(q['coast']['self']['z']-98.425)<.12 and q['coast']['web']['l']
assert all(r['web']['go'] and r['driver']=='human' and r['web']['l']for k,r in e if k not in ('menu','controls'))
assert [q[k]['page'] for k in ('book','next','route','file')]==[1,2,3,4]
assert q['finder']['station']=='shore' and q['longlens']['station']=='upper'
steps=[];views=[];changes=[];stops=[]
for i,r in enumerate(rows):
 assert r['pending']==0 and r['rendering'] and 'lease' not in r
 if not i:continue
 a=rows[i-1];dt=r['time']-a['time'];assert dt>=0 and r['tick']>=a['tick']
 assert math.dist([a['self'][d]for d in 'xyz'],[r['self'][d]for d in 'xyz']) < 400*(dt+.26),(i,dt,r['stage'])
 if r['rope']!=a['rope']:changes.append((r['rope'],round(r['progress'],2)))
 if r['observations']!=a['observations']:
    assert a['steady'] and r['observations']==a['observations']+1
    steps.append((a['station'],a['steps'],a['time']))
assert [r[0]for r in steps]==['shore','upper']and len(changes)==6
for i,h in enumerate((565,1142,511)):
 z=lambda k:q[k+str(i)]['self']['z']
 assert abs(z('exit')-z('rest')-h)<44
 assert abs(z('downlook')-z('up'))<.7 and z('lower')<z('up')-24
 assert q['downlook'+str(i)]['pitch']<-56
assert rows[-1]['progress']>1306.5 and rows[-1]['self']['z']>24550 and rows[-1]['observations']==2
for name,r in e:
 with Image.open(p/(name+'.png'))as im:
    im.load();assert im.size==(1440,810) and ImageStat.Stat(im.convert('L')).stddev[0]>7
    views.append(r['web']['f'])
assert all(b>a for a,b in zip(views[1:],views[2:]))
print('Continuous browser walk',len(rows),'samples',len(e),'screens, steps',rows[-1]['steps'],'elapsed',rows[-1]['time'],'exposures',steps,'rope',changes)
assert q['island']['web']['sound']>.009
frames=0;last=0
for k in ['opening','trail0','wall0','trail1','wall1','trail2','wall2','trail3','ending']:
 seq=json.loads((p/(k+'.cadence')).read_text());assert len(seq)>8 and seq[0][1]>last and all(y[1]>x[1]for x,y in zip(seq,seq[1:]))
 last=seq[-1][1];frames+=len(seq);dt=[b[0]-a[0]for a,b in zip(seq,seq[1:])];rate=1000/statistics.mean(dt);p95=sorted(dt)[math.ceil(.95*len(dt))-1];worst=max(dt)
 print(k,len(seq),'fps/p95/max',round(rate,2),round(p95,2),round(worst,2),'gaps >250ms',sum(v>250 for v in dt))
 if rate<=18 or p95>=129 or worst>=250:stops.append(k)
print('Browser frame updates',frames,'pacing outliers',stops)
assert not stops,'inspect long-frame events, including capture overhead'
