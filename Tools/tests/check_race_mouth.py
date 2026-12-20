"""The draw closes the wet-side port, not just an invisible walk limit."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

folder=Path(sys.argv[1])

def shape(tag):
    p=folder/('SM_'+tag+'.bin');assert p.is_file(),('no second closure behind the abacus',tag)
    v,t=load(p);return v[t,:3].astype(float)

leaf=shape('SideDraw');a,b=leaf.min((0,1)),leaf.max((0,1))
assert a[0]>103.136 and b[0]<103.41 and b[0]-a[0]>.065
assert .32<a[2]<.4 and 2.45<b[2]<2.67
assert a[1]<-2.67 and b[1]>-1.33
# A body cannot fit through the upright slots of a closed screen.
low=leaf.min(1);high=leaf.max(1)
for z in [1.,1.4,1.97]:
    edges=np.sort(leaf[(low[:,2]<z)&(high[:,2]>z),:,1].ravel())
    assert len(edges) and np.diff(edges).max()<.131 and edges[0]<-2.62 and edges[-1]>-1.38
# The mechanism slides in +Y. It needs a real unoccupied pocket across
# the entire travel, including the last few centimetres beyond admission.
assert a[1]+1.66*2.30/2.49>-1.39
static=np.concatenate([shape(k)for k in ('DryGardenBody','DryGardenTools','MeasureStreet','Headworks','Charge')])
hit=(static.max(1)>a+[.0001,0.,.005]).all(1)&(static.min(1)<b+[-.0001,1.66,-.005]).all(1)
assert not np.any(hit),('screen clips structure',hit.sum(),static[hit][:3].mean(1))
print('Wet leaf covers the low mouth, slides clear before entry and fits its chase throughout the draw.')
