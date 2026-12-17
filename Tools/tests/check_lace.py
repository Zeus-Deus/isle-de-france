"""Physical occupancy and sublayers of the uncoloured foam atlas. Require
both narrow collapsed channels and very small cells. A smooth random tint,
a grayscale foam photo or one opaque threshold must not pass.
"""
from pathlib import Path
import sys,cv2,numpy as np
p=Path(sys.argv[1])/'T_WetLace.png';assert p.exists(),'no fine channel wall field'
a=cv2.imread(str(p),-1);assert a.shape==(2048,2048,4)
b,g,r,w=[x.astype('f')/255. for x in cv2.split(a)];print('Lace cover, min, dense, SD',np.round([[v.mean(),np.mean(v<.085),np.mean(v>.87),v.std()] for v in (r,g,b,w)],4))
assert .044<r.mean()<.39 and (r>.65).mean()>.02 and (r<.06).mean()>.32
assert np.std(g)>.129 and np.mean(g>.79)>.022 and np.ptp(b)>.83 and w.std()>.12
for u in (r,g,w):
 step=np.mean(abs(np.diff(u,axis=1)));assert np.mean(abs(u[:,0]-u[:,-1]))<1.6*step+.004
v=cv2.morphologyEx((r<.28).astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1'));s=cv2.connectedComponentsWithStats(v,8)[2][1:,4];print('Resolved close cells, small and broader holes',len(s),np.sum((s>16)&(s<155)),np.sum((s>304)&(s<3800)));assert np.sum((s>16)&(s<155))>280 and np.sum((s>304)&(s<3800))>178
