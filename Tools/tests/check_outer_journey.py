"""Black box browser motion during the continuous launch journey."""
from pathlib import Path
import sys,json,math,statistics
from PIL import Image,ImageStat
p=Path(sys.argv[1]);visits=[json.loads(line)for line in(p/'cruise.jsonl').read_text().splitlines()];ev=dict(json.loads((p/'outer.json').read_text()))
assert ev['start']['launch']=='foot' and visits[0]['driver']=='agent' and visits[-1]['driver']=='agent'
assert not visits[-1]['goal'] and len(visits)>700
if(p/'air.jsonl').exists():
  last=json.loads((p/'air.jsonl').read_text().splitlines()[-1]);assert last['self']==visits[0]['self'] and visits[0]['tick']>=last['tick'] and last['observations']==2
ids=[];xy=lambda r:[r['self'][k] for k in 'xyz'];phases=[];course=[];heights=[];pilot=[]
for i,r in enumerate(visits):
    assert 'lease' not in r and r['observations']==visits[0]['observations'] and not r['pending'] and r['rendering']
    if i:
        a=visits[i-1];dt=r['time']-a['time'];assert dt>0 and r['tick']>=a['tick']
        assert math.dist(xy(r),xy(a))<1400*(dt+.17),(i,dt,r['self'],a['self'])
    if not phases or phases[-1]!=r['launch']:phases.append(r['launch'])
    if r['launch']=='helm':
        assert not r['grounded'] and r['clear_cm']>1.2 and r['fold']>.999
        pilot.append(r);heights.append(r['self']['z']);course.append(r['boat_distance'])
assert phases[:7]==['foot','boarding','deck','start','helm','stop','deck'],phases
assert ev['feet']['pitch']< -60 and ev['boot']['pitch']< -45 and ev['hands']['rung']>2.32
assert ev['closed']['deck_x']>110 and ev['open']['lid']>.99 and not ev['open']['dial']
assert ev['dial']['dial']>.99 and ev['dial']['charted']==(visits[0]['observations']==2)
assert not ev['stowed']['lid'] and ev['direct']['way']>.18 and not ev['direct']['course']
assert ev['swung']['course'] and not ev['interrupted']['course'] and ev['resume']['course']
assert ev['release']['driver']==ev['still']['driver']=='agent' and ev['still']['boat_distance']==ev['release']['boat_distance']
assert ev['again']['driver']=='human' and not ev['again']['course'] and ev['away']['course']
assert max(r['way']for r in pilot)>8. and max(r['wake_cm']for r in pilot)>2 and max(r['wash_pages']for r in pilot)>800
assert max(heights)-min(heights)>29 and min(r['sounder']for r in pilot)<1.9 and max(r['sounder']for r in pilot)>140
assert all(b>=a for a,b in zip(course,course[1:])) and course[-1]>850
assert math.hypot(ev['cut']['boat_x']+445,ev['cut']['boat_y']+761)<4.4
if 'free'in ev:
    assert phases[7:]==['start','helm','stop','deck','ashore','foot'],phases
    assert course[-1]>1700 and math.hypot(ev['stepoff']['boat_x']-41.,ev['stepoff']['boat_y']+12.)<2.1
    assert math.dist(xy(ev['free']),xy(ev['bed']))>20
lastid=0
for title,r in ev.items():
    with Image.open(p/('sea-'+title+'.png'))as im:
        im.load();assert im.size==(1440,810) and ImageStat.Stat(im.convert('L')).stddev[0]>7
    web=r['web'];assert web['f']>lastid;lastid=web['f']
    if title not in ('release','still'):assert web['go'] and web['l'] and r['driver']=='human',title
assert ev['cut']['web']['sound']>.01
print('Browser',phases,'samples',len(visits),'swell cm',round(max(heights)-min(heights),2),'path m',round(course[-1],1),'max wash cm',round(max(r['wake_cm']for r in pilot),2),'deepest m',round(max(r['sounder']for r in pilot),2))
for k in ['board','deck','bearing','bluewater','final']+(['returning']if 'free'in ev else []):
    seq=json.loads((p/(k+'.cadence')).read_text());assert len(seq)>30 and all(b[1]>a[1] for a,b in zip(seq,seq[1:]))
    dt=[b[0]-a[0]for a,b in zip(seq,seq[1:])];hz=1000/statistics.mean(dt);p95=sorted(dt)[math.ceil(.95*len(dt))-1]
    print(k,'distinct',len(seq),'fps/p95/max ms',round(hz,2),round(p95,2),round(max(dt),2))
    assert hz>18 and p95<129 and max(dt)<250,'inconsistent cadence'
