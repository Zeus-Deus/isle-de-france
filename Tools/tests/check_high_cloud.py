"""Light-function control at a fixed cloud bank. A change to the low sky
must never move the sun or mask out the opening used for a ray from the rock.
"""
from pathlib import Path
import sys,cv2,numpy as np
p,q=map(Path,sys.argv[1:]);a,b=[cv2.imread(str(path/'T_Sky.hdr'),-1)for path in(p,q)]
assert a.shape==b.shape==(2048,8192,3) and np.isfinite(b).all()
old=a[-486:-140,5528:6860];new=b[-486:-140,5528:6860];delta=np.mean(abs(old-new),2)
print('Difference, original and revised median clear-sky B/R',np.percentile(delta,[25,50,95]),np.median(old[:,:,0]/old[:,:,2]),np.median(new[:,:,0]/new[:,:,2]));assert np.median(delta)>.09 and np.percentile(delta,95)<2. and np.median(new[:,:,0]/new[:,:,2])>np.median(old[:,:,0]/old[:,:,2])*1.15,'no alteration to grey marine cloud base'
assert np.array_equal(a[:,3630:4540],b[:,3630:4540]),'do not paint over the western sun and cloud map'
assert np.array_equal(a[-17:],b[-17:]) and np.array_equal(a[:540],b[:540]) and np.array_equal(a[:,:290],b[:,:290])
