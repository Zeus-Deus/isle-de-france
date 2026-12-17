"""Pinhole sanity: a first-person garment must have an opaque front yoke between
upper thighs, under the shirt, not a hollow elliptical tube cut off at the ribs."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'SM_Shirt.bin';_,n,t,_=np.fromfile(p,'<u4',4)
a=np.memmap(p,'<f4',mode='r',offset=16,shape=(n,18));v=a[:,:3]
print('waist vertical, side and fore range:',v.min(0),v.max(0))
assert v[:,2].min()<-.11 and v[:,1].max()>.19,'no trouser yoke below shirt'
sel=(v[:,2]<-.04)&(v[:,0]>.05)&(abs(v[:,1])<.034)
assert sel.sum()>40 and np.ptp(v[sel,2])>.07
assert not (v[:,2].max()>.39)
print('Continuous waist down to trousers')
