"""Independent browser witness: leave the live shoulder by wing and walk on sand.

This test consumes spectator positions and browser presentation IDs, never a
recorder clip. Pair it with the same visit's check_web_journey ascent proof.
"""
from pathlib import Path
import sys,json,math,statistics
from PIL import Image,ImageStat
p=Path(sys.argv[1]);walk=[json.loads(line)for line in(p/'path.jsonl').read_text().splitlines()]
assert walk[-1]['observations']==2 and walk[-1]['progress']>1306.5
assert walk[-1].get('wing')=='foot','no pilot at the shoulder'
rows=[json.loads(line) for line in (p/'air.jsonl').read_text().splitlines()]
events=dict(json.loads((p/'return.json').read_text()));assert len(events)>16
at=lambda q:[q['self'][k] for k in 'xyz']
assert rows[0]['tick']>=walk[-1]['tick'] and math.dist(at(rows[0]),at(walk[-1]))<2.
assert rows[-1]['driver']=='agent' and not rows[-1]['goal']
assert len(rows)>840 and all(r['observations']==2 and r['pending']==0 and 'lease' not in r and r['rendering'] for r in rows)
changes=[];flight=[];last=rows[0];jumps=[]
for j,r in enumerate(rows):
    if j:
        dt=r['time']-last['time'];shift=math.dist(at(r),at(last));assert dt>0 and r['tick']>=last['tick']
        assert shift<1800*(dt+.15),(j,shift,dt)
        jumps.append(shift)
    if not j or last['wing']!=r['wing']:changes.append(r['wing'])
    if r['wing']=='free':flight.append(r)
    last=r
print('Pilot observed',changes,len(flight),'samples; max displacement cm',round(max(jumps),1))
assert changes==['foot','fit','ready','free','rollout','foot'] and len(flight)>780
assert set(r['steps']for r in flight)=={flight[0]['steps']}
assert not any(r['rope']or not r['belt'] for r in flight)
assert events['bag']['by_wing'] and events['fit']['wing']=='fit' and events['held']['wing']=='ready' and events['held']['run']==0
assert events['free']['assisted'] and not events['turn']['assisted'] and events['guided']['assisted']
assert events['below']['pitch']<-58 and events['canopy']['pitch']>62 and max(abs(r['bank'])for r in flight)>14
assert events['released']['driver']==events['suspended']['driver']=='agent'
assert math.dist(at(events['released']),at(events['suspended']))<1. and events['rejoin']['driver']=='human'
assert flight[-1]['travelled']>1580 and flight[-1]['flare']>.85 and flight[-1]['airspeed']<6.2
assert flight[0]['self']['z']>24500 and flight[-1]['self']['z']<85
assert all(b['travelled']>=a['travelled'] for a,b in zip(flight,flight[1:]))
assert math.hypot(events['sand']['self']['x']-4165,events['sand']['self']['y']-330)<540
assert rows[-1]['steps']>flight[-1]['steps']+3 and math.dist(at(events['sand']),at(events['walk']))>44
lastid=0
for title,view in events.items():
    with Image.open(p/('air-'+title+'.png')) as im:
        im.load();assert im.size==(1440,810) and ImageStat.Stat(im.convert('L')).stddev[0]>7
    assert view['web']['f']>lastid;lastid=view['web']['f']
    if title not in ('released','suspended'):assert view['web']['go'] and view['web']['l'] and view['driver']=='human'
for k in ('launch','glide','return'):
    seq=json.loads((p/(k+'.cadence')).read_text());assert len(seq)>30 and all(b[1]>a[1] for a,b in zip(seq,seq[1:]))
    gaps=[b[0]-a[0] for a,b in zip(seq,seq[1:])];hz=1000/statistics.mean(gaps);p95=sorted(gaps)[math.ceil(.95*len(gaps))-1]
    print(k,'distinct',len(seq),'fps/p95/max milliseconds',round(hz,2),round(p95,2),round(max(gaps),2))
    assert hz>18 and p95<129 and max(gaps)<250
print('Browser descent m',round(flight[-1]['travelled'],1),'final approach m/s',round(flight[-1]['airspeed'],2),'walk on sand steps',rows[-1]['steps']-flight[-1]['steps'])
