"""Earned berth and wet lock in one ordinary browser journey, not the stopped-boat study.

Run alongside check_wet_journey; evidence is the spectator log, rendered views,
and the stereo monitor of the isolated browser sink (48 kHz, s16le).
"""
from pathlib import Path
import sys,json,math
import numpy as np

p=Path(sys.argv[1]);marks=json.loads((p/'stages.json').read_text());ev=dict(marks)
rows=[json.loads(line) for line in (p/'swim.jsonl').read_text().splitlines()]
path='start port hands deck open dial stowed steering throttle passage interrupt resume idle still leave cut cross stop berth ready fromrail float daylight drop pressure door roof handle1 wind1 outerOpen handle2 wind2 lowering falling under innerOpen street turn vault surface brow air stairs feet grate listen released rest out down sink returngate behind high unwind openSea alongside catch aboard empty end'.split()
assert all(k in ev for k in path),'expected the earned crossing and the entire wet return'
assert len(ev)==len(marks) and all(ev[a]['tick']<ev[b]['tick'] for a,b in zip(path,path[1:]))
assert rows[0]['driver']==rows[-1]['driver']=='agent' and all(v['observations']==2 and v['rendering'] and not v['pending'] and 'lease' not in v for v in rows)
assert not ev['deck']['charted'] and ev['dial']['charted'] and ev['dial']['dial']>.99
assert ev['throttle']['way']>.18 and not ev['throttle']['course'] and ev['passage']['goal']=='pass'
assert not ev['interrupt']['course'] and ev['resume']['course'] and not ev['idle']['throttle'] and ev['idle']['boat_distance']==ev['still']['boat_distance']
for m in ('cut','stop'):
    q=ev[m];assert not q['goal'] and not q['course'] and not q['deep_rail'] and q['launch']=='helm' and abs(q['way'])<.4
assert ev['cross']['goal']=='sounding' and ev['berth']['deep_rail'] and ev['berth']['launch']=='deck'
berth=ev['berth'];assert math.hypot(berth['boat_x']+544.-28.*math.cos(math.radians(22)),berth['boat_y']+785.-28.*math.sin(math.radians(22)))<3.
assert berth['boat_distance']-ev['cut']['boat_distance']>65 and berth['boat_distance']>890
assert not ev['float']['immersed'] and ev['daylight']['lamp_power']>.99
assert ev['pressure']['wrist']>.98 and ev['pressure']['dial_m']>13 and ev['pressure']['wet_mix']>.99
inside=[q for q in rows if q.get('inside')];assert len(inside)>250 and all(q['swim'] and q['equipped'] and q['lamp'] for q in inside)
assert not any(q['outer']*q['inner']>0. or (0.<q['head']<1. and max(q['inner'],q['outer'])>0.) for q in inside)
assert ev['handle1']['outer']==ev['handle1']['inner']==0 and ev['outerOpen']['outer']>.98
assert ev['handle2']['outer']>.98 and ev['handle2']['head']==0 and ev['innerOpen']['head']==1
assert ev['under']['dial_m']<ev['falling']['dial_m']-3. and ev['under']['wrist']>.9
assert ev['turn']['immersed'] and not ev['surface']['immersed'] and ev['brow']['mask_lift']==1.
assert ev['air']['dial_m']<.06 and ev['air']['wrist']>.95 and ev['air']['wet_mix']==0.
assert ev['stairs']['standing'] and ev['feet']['pitch']< -52 and ev['grate']['chain']>99.5 and ev['grate']['steps']-ev['stairs']['steps']>16
assert ev['rest']['driver']==ev['released']['driver']=='agent' and ev['rest']['self']==ev['released']['self']
dry=[q for q in inside if q['standing']];assert all(not q['immersed'] and q['mask_lift']==1. for q in dry)
assert len({q['reserve'] for q in dry})==1 and ev['out']['goal']=='return'
assert not ev['openSea']['inside'] and not ev['alongside']['immersed'] and not ev['alongside']['goal']
assert ev['alongside']['swum']>243 and .31<ev['alongside']['reserve']<.92
assert not ev['empty']['equipped'] and not ev['empty']['swim'] and not ev['empty']['lamp']
assert not ev['end']['goal'] and ev['end']['driver']=='agent'
track=np.memmap(p/'monitor.pcm',dtype='<i2',mode='r').reshape(-1,2)
for left,right in [('daylight','drop'),('handle1','innerOpen'),('street','vault'),('brow','stairs'),('stairs','listen'),('out','alongside')]:
    start,end=ev[left]['pcm'],ev[right]['pcm'];length=end-start;assert length>2*48000 and end<=len(track)
    t=ev[right]['time']-ev[left]['time'];assert abs(length/48000.-t)<.5
    buf=track[start:start+length//960*960].astype('f').reshape(-1,960,2)
    levels=np.sqrt(np.mean(buf*buf,axis=1));signal=levels.min(axis=1)>7
    quiet=np.diff(np.r_[-1,np.flatnonzero(signal),len(signal)]).max()-1
    print(left,right,'seconds',round(length/48000,2),'median L/R',np.median(levels,axis=0).round(1),'active %',round(signal.mean()*100,1),'longest quiet ms',quiet*20)
    assert np.min(np.median(levels,axis=0))>30 and signal.mean()>.80 and quiet<15,('browser audio missing',left)
assert np.max(np.abs(track[-19200:].astype('i4')))==0,'audio after handback'
print('Two exposures, chart, two landfalls, isolated gates, descent, walk, withdrawal and browser sound.',len(rows),'observations;',len(ev),'views.')
