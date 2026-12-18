"""One fixed-clock stopped-boat trip through the two pressure leaves and back.

This capture does not prove that the berth can be earned. Require the paired
negatives and the actual helm in the browser independently.
"""
from pathlib import Path
import sys,json,csv
import numpy as np

p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate'];n=m['frames']
assert m['route']=='tideline' and (p/'gate.csv').is_file(), 'no return gallery in this take'
assert not m['pending'] and m['hw_lumen'] and m['screen']==100 and not m['bench']
def rows(name):
    with (p/(name+'.csv')).open() as f:q=list(csv.DictReader(f))
    assert len(q)==n and all(int(v['frame'])==i for i,v in enumerate(q)),name
    return q
r,s,g,a,h,o=map(rows,('route','dive','gate','launch','gauge','outfit'))
def f(k,u=g):
    q=np.array([float(i[k])for i in u]);assert np.isfinite(q).all(),k
    return q
def edges(q):return np.flatnonzero(q[1:]!=q[:-1])+1
assert all(v['driver']=='input' and int(v['pending'])==0 for v in r)
phase=np.array([v['phase'] for v in a]);marks=[(j,phase[j])for j in [0,*edges(phase)]]
print('Transfers',[(int(j),str(t)) for j,t in marks])
assert [t for _,t in marks]==['deck','overboard','swim','court','swim','boarding','deck']
assert not np.any(f('motor',o)) and not np.any(f('revs',a)) and not np.any(f('speed',a))
assert not np.any(f('contact',a)) and min(f('clear',a))>1.2
swim=f('swim',s)>.5;wet=f('wet',s)>.5;inside=f('inside')>.5;stand=f('stand')>.5;covered=f('load')>.999
assert np.array_equal(swim,(phase=='swim')|stand) and np.array_equal(phase=='court',stand)
assert len(edges(swim))==len(edges(inside))==len(edges(stand))==2
assert len(edges(wet))==4 and not wet[0] and not wet[-1],('waterline chatter',edges(wet))
assert np.min(f('equipped',o)[swim])==1 and f('time',o)[0]==f('time',o)[-1]==0
x,y,z=f('x'),f('y'),f('z');reverse=f('back')>.5
assert list(f('stage')[np.r_[0,edges(f('stage'))]])==list(range(13))
assert min(x)<-23. and max(x)>99.5 and np.sum(stand)>fps*16 and np.sum(reverse)>fps*87
stage=f('stage');hand=f('handle');gap=f('gap');contact=f('contact');read=f('read',h)
assert np.max(read[inside])>.98 and np.max(read[inside&~wet])>.98
assert sum(v['key']=='ShiftJ' for v in r)==1 and np.any(reverse&(x>95.))
for j,(stop,side) in enumerate(((9.12,-1.65),(19.12,-1.65))):
    moving=(hand==j)&(contact>0.);carrying=(hand==j)&(contact>.40)&(contact<.90)
    # Drive queues an edge on the PlayerController. It is consumed by
    # the next input tick; require that precise edge and a new reach.
    t=np.flatnonzero(moving);assert len(t)>fps and t[0]>0
    press=t[0]-1;assert r[press]['key']=='E' and contact[press]==0 and hand[press]<0
    assert stage[press]==2+j*2 and stage[press-1]==stage[press]-1
    assert abs(x[t[0]]-stop)<.32 and abs(y[t[0]]-side)<.32
    assert np.all(wet[t]) and np.all(inside[t]) and not np.any(reverse[t]) and np.max(read[t])<.05
    assert carrying.sum()>fps*.32 and gap[carrying].min()>=0 and gap[carrying].max()<1.,('not holding the pull',j,gap[carrying].max())
    print('Loaded grip',j,'frames',int(t[0]),int(t[-1]),'maximum gap cm',gap[carrying].max())
first,last,head=f('first'),f('last'),f('head');assert first.max()==last.max()==head.max()==1.
assert max(first*last)==0 and not (first[-1] or last[-1] or head[-1])
assert len(edges(head>.5))==2 and max(np.abs(np.diff(head)))*fps<.40
assert np.all(head[first>0.]==0.) and np.all(head[last>0.]==1.)
for leaf,at in ((first,11.),(last,21.)):
    over=inside&(np.abs(x-at)<.65);assert np.sum(over&reverse)>fps*.45 and np.sum(over&~reverse)>fps*.45
    assert np.min(leaf[over])>.90 and np.max(np.abs(np.diff(leaf)))*fps<.60
assert np.all(f('lens',s)[wet]==1.) and f('audio',s)[wet].max()>.95
assert np.all(f('audio',s)[stand]==0.) and np.max(f('mask')[stand])==1.
assert len(edges(f('mask')>.50))==2 and not np.any(f('mask')[~inside])
assert np.min(f('pressure')[inside])==0. and np.max(f('pressure')[inside])>13.
assert np.min(f('light')[inside])>.99 and np.all(f('beam_on',h)[inside])
assert np.max(f('palm_gap',h)[inside])<.08 and np.max(f('mount',h)[inside])<.02 and np.max(f('light_gap',h)[inside])<.06
assert np.min(f('wrist',h)[swim])==np.min(f('long_hand',h)[swim])==np.min(f('short_hand',h)[swim])==1
reserve=f('reserve',s);assert np.all(np.diff(reserve[swim])<1.e-5) and .38<reserve[swim].min()<.90
assert np.ptp(reserve[stand])<.00001 and np.max(f('fins',s)[stand])==0 and np.min(f('fins',s)[swim&~inside])==1
assert np.ptp(f('steps',r)[covered])>26 and max(f('travel',s))>245.
assert np.min(f('clear',s)[swim])>.325 and max(f('span',s)[swim])<59.81
assert np.min(f('head',s)[swim])>9.,'hand in head'
eye=np.stack([f('eye'+k,r)for k in 'xyz'],1);speed=fps*np.linalg.norm(np.diff(eye,axis=0),axis=-1)
print('Body travel m',round(max(f('travel',s)),1),'peak eye cm/s',round(speed.max(),2),'frame',speed.argmax(),'gas remaining',round(min(reserve[swim]),4))
assert speed.max()<250., 'camera jumps'
print('Reversible wet lock, held grips, pressure, second waterline, continuous mask and walking return.')
