"""Conservation sanity checks for the shore forcing before art direction.
Reject a non-stationary lake, negative water depths or unstable Courant steps."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
assert (Path(__file__).resolve().parents[1]/'coast/comber.py').is_file(), 'no shallow solver'
import comber
x,bed=comber.section();h=np.maximum(-bed,0.);u=h*0;mass=h.sum();q=h.copy()
for i in range(250):
    h,u=comber.advance(bed,h,u,0.,0.,True)
print('Rest state max elevation error / change in mass / residual velocity',abs(q-h).max(),abs(h.sum()-mass),abs(u).max())
assert abs(q-h).max()<2e-6 and abs(u).max()<1.e-5 and abs(h.sum()-mass)<2e-5
h=h+.11*np.exp(-((x+5.)/.4)**2);mass=h.sum()
for i in range(1150):
    h,u=comber.advance(bed,h,u,0.,0.,True)
    assert np.min(h)>=0 and np.isfinite(u).all() and np.max(np.abs(u))<3.2
print('Closed pool mass loss, highest runup and velocity',abs(h.sum()-mass),x[h>.002].max(),abs(u).max());assert abs(h.sum()-mass)<.002
