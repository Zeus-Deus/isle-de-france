"""Check real component selection, wrist contact and ceramic rotation in both directions."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
def rows(name):
    with (p/(name+'.csv')).open()as f:q=list(csv.DictReader(f))
    assert len(q)==m['frames'] and all(i==int(r['frame'])for i,r in enumerate(q));return q
g,d,h=map(rows,('gate','dive','gauge'))
assert {'curl','roll_deg','slide_mm','side_mm','palm_error'}<=g[0].keys(),'no intermediate palm readback'
def f(k,q=g):
    a=np.asarray([float(x[k])for x in q]);assert np.isfinite(a).all();return a
pose,roll,slide=f('curl'),f('roll_deg'),f('slide_mm');hand=f('handle');special=pose>0
assert np.all((pose>=0)&(pose<=4)) and np.array_equal(pose==4,f('crank')==1)
assert np.all(hand[special]>=0) and np.all(f('left_open',h)[special]==0)
assert np.max(f('side_mm')[special])<.03 and np.max(f('palm_error')[special])<.05
assert np.all(f('span',d)[special]<59.) and np.all(f('mount',h)[special]<.02)
for i in [0,1]:
    t=np.flatnonzero(hand==i);assert np.all(np.diff(t)==1)
    key=pose[t];stops=np.r_[0,np.flatnonzero(np.diff(key)!=0)+1]
    assert list(key[stops])==[0,1,2,3,4,3,2,1,0],(i,key)
    for a,b,k in [(12,15,1),(6,12,2),(0,6,3),(0,0,4)]:
        shift=slide[t[key==k]];assert min(shift)>a-.03 and max(shift)<b+.03,(i,k,shift)
    arc=roll[t];assert abs(arc[0])<.01 and abs(arc[-1]-22.)<.01 and np.min(np.diff(arc))>-.01
    moving=np.r_[False,np.diff(arc)>.01];assert np.all(key[moving]==4) and sum(moving)>fps*.24
    assert max(np.abs(np.diff(slide[t[key>0]])))<5.4
    print('Barrel',i,'wrist beats',t[stops].tolist(),'peak off-axis mm',round(float(max(f('side_mm')[t[key>0]])),4))
print('No sliding during the load. Compare the thumb and sleeve in motion.')
