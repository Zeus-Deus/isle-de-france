"""Reject hair-thin repetitive brush clumps that read as geometric dashes.
Variation in bend and lateral spread is more useful here than extra scatter."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'wrack'/'out';folds=[]
for j in range(1,6):
    with np.load(p/f'SM_WrackNeedles{j}.npz') as q:
        t=q['t'];v=q['p'];edges=np.linalg.norm(v[t[:,0]]-v[t[:,1]],axis=1)*1000
        folds.append([np.percentile(edges[edges<2.1],65),np.ptp(v[:,2])*1000])
print('Needle local widths and height ranges in mm',np.array(folds).round(2))
assert np.median(folds,axis=0)[0]>.96 and np.median(folds,axis=0)[1]>4.55,'subpixel pressed mats'
