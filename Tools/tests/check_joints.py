"""The cut above the central buttress must have relief in metres. Verify
changes only at Le Morne, not in the Black River ranges or survey edge. Use
actual DEM-space chart nodes before the normal and wedge splits.
"""
from pathlib import Path
import sys,numpy as np
p,q=map(Path,sys.argv[1:]);a=np.load(p/'headwall.npy');b=np.load(q/'headwall.npy');assert a.shape==b.shape and np.isfinite(b).all()
x,y,z=a.T;delta=b-a
mask=(x>65)&(x<255)&(z>225)&(z<427)&(y<935);limit=(x< -262)|(x>581)|(z<112)|(z>533)|(y>1204)
val=delta[mask,1];print('Median, upper and lower quartiles and tails of exposed wall offset m',np.round(np.percentile(val,[1,25,50,75,99]),3));assert np.ptp(val)>19. and (val>8.).mean()>.035 and (val<-3.).mean()>.025,'no narrow cleft or flanking ridge'
assert np.max(abs(delta[limit]))==0 and np.max(abs(delta[:,1]))<42 and np.max(abs(delta[:,2]))<.002 and np.max(abs(delta[:,0]))<.002,'moved unrelated mountain survey or summit'
assert np.max(abs(delta[:,1]))>13. and (np.linalg.norm(delta,axis=1)>.25).mean()<.43
