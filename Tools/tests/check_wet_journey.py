"""Controls + physical sequence, independently from a named browser automation run."""
from pathlib import Path
import sys,json,statistics,math
from PIL import Image,ImageStat
p=Path(sys.argv[1]);ev=dict(json.loads((p/'stages.json').read_text()));v=[json.loads(line)for line in(p/'swim.jsonl').read_text().splitlines()]
assert v[0]['driver']==v[-1]['driver']=='agent' and not v[-1]['goal'] and not v[-1].get('course')
xyz=lambda q:tuple(q['self'][k] for k in 'xyz')
for j,q in enumerate(v):
    assert 'lease' not in q and q['rendering'] and q['pending']==0 and q['observations']==v[0]['observations']
    if j:
        a=v[j-1];dt=q['time']-a['time'];assert q['tick']>=a['tick'] and dt>0.
        assert math.dist(xyz(q),xyz(a))<(dt+.22)*(1450 if q['launch']=='helm' else 660),(j,'jump',dt,q['launch'])
    if q['launch']=='helm':assert q['fold']>.99 and not q['grounded'] and q['clear_cm']>1.18
    if q['immersed']:assert q['swim'] and q['depth']>-.051
    if q['lamp']:assert q['equipped'] and q['swim']
last=0
for title,q in ev.items():
    with Image.open(p/(title+'.png'))as im:
        im.load();assert im.size==(1440,810) and ImageStat.Stat(im.convert('L')).stddev[0]>7,(title,'blank')
    w=q['web'];assert w['f']>last and w['go']==(q['driver']=='human') and (w['l'] or not w['go']),title
    last=w['f']
if 'manual'in ev:
    assert ev['manual']['way']>.18 and not ev['manual']['course'] and ev['pilot']['goal']=='reef'
    assert ev['resume']['course'] and not ev['interrupt']['course'] and not ev['idle']['throttle']
    assert ev['idle']['boat_distance']==ev['still']['boat_distance'] and ev['leave']['course']
    cut=ev['cut'];assert cut['launch']=='deck' and cut['deep_rail'] and cut['port_depth']>1.72
    assert math.hypot(cut['boat_x']+414,cut['boat_y']+568)<4.2 and cut['boat_distance']>630
    print('Arrival',round(cut['boat_distance'],1),'metres, port clearance',round(cut['port_depth'],2))
if 'glass' in ev:
    assert ev['rack']['launch']=='deck' and ev['glass']['fitting'] and ev['lift']['handle']>5.9 and ev['ready']['equipped']
    assert ev['fromrail']['launch']=='overboard' and ev['float']['swim'] and ev['float']['equipped']
if 'station' in ev:
    assert ev['stroke']['goal']=='reef' and ev['entered']['immersed'] and ev['blue']['wet_mix']>.97
    assert ev['gauge']['wrist']>.94 and abs(ev['gauge']['depth']-ev['gauge']['dial_m'])<.32
    assert not ev['reach']['lamp'] and ev['torch']['lamp_power']>.99 and ev['lit']['wrist']>.96
    assert ev['lit']['reserve']<ev['blue']['reserve']<1. and ev['lit']['web']['sound']>.01
    assert ev['released']['driver']==ev['rest']['driver']=='agent' and xyz(ev['released'])==xyz(ev['rest'])
    assert ev['released']['reserve']==ev['rest']['reserve'] and not ev['surface']['immersed'] and not ev['surface']['lamp']
    assert ev['surface']['swim'] and math.hypot(ev['station']['self']['x']*.01+422,ev['station']['self']['y']*.01+580)<1.
    print('Watch',round(ev['gauge']['dial_m'],2),'m, peak depth %.2f m'%max(t['depth']for t in v),'gas remaining %.4f'%ev['surface']['reserve'])
if 'alongside' in ev:
    assert ev['tow']['goal']=='rail' and ev['catch']['launch']=='boarding' and not ev['alongside']['immersed']
    assert ev['aboard']['equipped'] and not ev['empty']['equipped'] and not ev['empty']['fitting']
if 'home' in ev:
    assert ev['home']['goal']=='shore' and ev['over']['launch']=='ashore' and ev['bed']['launch']=='foot'
    q=ev['homePort'];assert not q['course'] and math.hypot(q['boat_x']-41,q['boat_y']+12)<3.6
    assert q['boat_distance']-ev['home']['boat_distance']>630. and not q['equipped']
    print('Back at the mooring',round(q['boat_distance'],1),'total metres')
if 'bay' in ev:
    assert not ev['bank']['swim'] and ev['wade']['swim'] and ev['bay']['swum']>45.
    assert not ev['bay']['equipped'] and ev['agent']['driver']=='agent'
if 'island' in ev:
    assert ev['under']['immersed'] and ev['under']['depth']>.47 and not ev['under']['equipped']
    assert ev['look']['reserve']<ev['under']['reserve'] and not ev['breathe']['immersed']
    assert ev['shallow']['swim'] and not ev['walking']['swim'] and ev['grove']['steps']>ev['walking']['steps']
    assert ev['grove']['self']['y']>90 and ev['again']['launch']=='foot'
blocks=list(sorted(p.glob('*.cadence')));assert blocks
for f in blocks:
    seq=json.loads(f.read_text());assert len(seq)>30 and all(b[1]>a[1] for a,b in zip(seq,seq[1:]))
    dt=[b[0]-a[0]for a,b in zip(seq,seq[1:])];hz=1000/statistics.mean(dt);p95=sorted(dt)[math.ceil(.95*len(dt))-1]
    print(f.stem,'presentations',len(seq),'fps/p95/worst ms',round(hz,2),round(p95,2),round(max(dt),2))
    assert hz>18 and p95<129 and max(dt)<250,'inconsistent cadence'
print('Checked',len(v),'observations',len(ev),'views',len(blocks),'blocks. Review the saved images too.')
