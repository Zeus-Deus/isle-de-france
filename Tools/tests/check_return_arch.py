"""A garden must start on this side of the scarp and actually open through the masonry."""
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load

src=Path(sys.argv[1]);v,t=load(src/'SM_Returns.bin');tri=v[t,:3]
a=tri.min(1);b=tri.max(1)

def occupied(x,X,y,Y,z,Z):
    return ((b[:,0]>=x)&(a[:,0]<=X)&(b[:,1]>=y)&(a[:,1]<=Y)&(b[:,2]>=z)&(a[:,2]<=Z))

# An actual head-and-cylinder corridor. A completely empty wall fails too:
# the arch MUST support the ceiling and the listener must still face a grate.
blocked=occupied(97.67,98.95,2.4,4.60,.355,2.44)
assert not blocked.any(),('blocked transverse passage',int(blocked.sum()))
for x,X in [(96.84,97.14),(99.41,99.61)]:
    for z in (.52,1.56,2.32):assert occupied(x,X,3.0,4.1,z,z+.08).any(),('missing door cheek',x,z)
assert occupied(98.12,98.53,3.05,4.06,2.50,3.18).any(),'missing lintel'
assert occupied(101.25,101.60,6.17,6.90,.96,2.32).sum()>150,'lost far return bars'
print('Unbroken 1.28 m branch and standing clearance, two bearing cheeks, lintel and original grate.')
