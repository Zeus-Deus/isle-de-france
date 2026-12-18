"""Read back actual moving surface packet centres and ages from the pool material."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
gate=list(csv.DictReader((p/'gate.csv').open()));assert len(gate)==m['frames'] and m['route']=='tideline'
assert 'ring_x' in gate[0], 'no dynamic pool material readback'
f=lambda k:np.array([float(i[k])for i in gate])
x,y,a=f('ring_x'),f('ring_y'),f('ring_age');active=a>=0
assert np.isfinite(a+x+y).all() and np.all(a<1.64) and np.all(f('inside')[active])
for back in (False,True):
    part=active&(f('back')==back);assert part.sum()>fps*6.
    start=np.flatnonzero(part&~np.r_[False,part[:-1]&(a[:-1]<a[1:])]);assert 18<=len(start)<=29
    stable=part[1:]&part[:-1]&(np.diff(a)>0)
    assert np.max(np.hypot(np.diff(x)[stable],np.diff(y)[stable]))<.0002
    assert max(abs(np.diff(a)[stable]-1./fps))<.00005
    assert max(np.hypot(x[start]-f('x')[start],y[start]-f('y')[start]))<.33
    assert np.max(np.abs(np.diff(x[start])))<.68
    assert (x[start[-1]]-x[start[0]])*(-1 if back else 1)>8.
    print('Outbound' if not back else 'Return',len(start),'contacts on actual pool material, limits',round(x[start].min(),2),round(x[start].max(),2))
assert not active[f('x')>89.].any()
print('No sliding contacts, no persistent wave on dry ground.')
