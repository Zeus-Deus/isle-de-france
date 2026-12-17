"""Bound the nearest filao roots to centimetre-scale surface relief. A whole
trunk is not an adequate metric for judging a root fan seen at less than 2 m."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'filao'/'out'
for k in 'ABCD':
    with np.load(p/f'SM_Filao{k}Bark.npz') as data:
        v=data['p'];t=data['t'];a=v[t].mean(axis=1)
        near=(a[:,2]<.47)&(a[:,2]>-.15)&(np.hypot(*a[:,:2].T)>.37)
        faces=v[t[near]];l=np.linalg.norm(faces[:,0]-faces[:,1],axis=1);print(k,'triangles in exposed fan + median/p90 edge (mm)',len(l),np.round(1000*np.percentile(l,[50,90]),2))
        assert len(l)>20500 and np.median(l)<.027 and np.percentile(l,90)<.047,'voxel contour is visible on the near root flare'
