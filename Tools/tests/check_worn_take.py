"""Bind glove skin, toggles, landing shoes and loose fins to the live presentation."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
assert m['route']=='tideline' and not m['pending']
def read(n):
    with (p/(n+'.csv')).open()as f:q=list(csv.DictReader(f))
    assert len(q)==m['frames'] and all(i==int(r['frame'])for i,r in enumerate(q));return q
g,d,h=map(read,('gate','dive','gauge'))
assert {'crank','left_sole','right_sole','loose_fins','fingers','stowage'}<=g[0].keys(),'missing component poses'
def v(k,q=g):
    col=np.array([float(i[k])for i in q]);assert np.isfinite(col).all();return col
age=1.29-v('contact');loaded=(v('handle')>=0)&(age>=.39)&(age<=.89)
assert np.array_equal(loaded,v('crank')==1.) and not np.any(v('left_open',h)[loaded])
for j in range(2):
    use=(v('handle')==j)&loaded
    assert use.sum()>fps*.40
    assert v('fingers')[use].min()>0. and v('fingers')[use].max()<.065,'crankhand not seated on rolled ceramic'
    assert v('span',d)[use].max()<59. and v('mount',h)[use].max()<.02
    print('Pull',j,'frames',int(use.sum()),'peak finger gap mm',round(float(v('fingers')[use].max())*10.,3))
wet=v('swim',d)>.5;firm=v('stand')>.5;stow=v('stowage');empty=v('loose_fins')
left,right=v('left_sole'),v('right_sole');assert np.all(left==right)
assert np.all((stow>=0.)&(stow<=1.)) and np.max(np.abs(np.diff(stow)))*fps<2.1
assert np.sum((stow>0.)&(stow<1.))>fps*1.6
assert np.all(stow[firm]==1.) and np.all(stow[~wet]==0.)
assert np.all(empty[firm]==2) and np.all(left[firm]==1.) and not np.any(v('fins',d)[firm])
assert np.array_equal(stow>0,empty==2) and np.array_equal(stow>0,left==1)
assert np.array_equal(wet&(stow==0.),v('fins',d)==1.)
print('Boots and loose fins transition independently from ordinary shoes and return to worn fins.')
