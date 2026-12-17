"""An eye-height pixel is almost a metre on the far forest. Mesh detail must
change the silhouette inside that scale, not just tint the same big green lumps."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'SM_BrabantCanopy.bin';_,n,t,_=np.fromfile(p,'<u4',4)
a=np.memmap(p,'<f4',mode='r',offset=16,shape=(n,18));tris=np.memmap(p,'<u4',mode='r',offset=16+72*int(n),shape=(t,3));v=a[:,:3]
d=np.linalg.norm(v[tris[::4,0]]-v[tris[::4,1]],axis=1);print('canopy triangles, median and P90 edge',t,np.round(np.percentile(d,[50,90]),2))
assert t>700000 and np.median(d)<1.9 and np.percentile(d,90)<4.2,'coarse rounded apron or sparse relief'
assert np.isfinite(a).all() and (a[:,15]>a[:,14]).mean()>.8
print('Fine-scale thickets cover the understory')
