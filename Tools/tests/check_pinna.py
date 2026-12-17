"""Near coconut pinnae: examine actual tapered tips, midrib folding and
the distribution of lengths. Width is the finished silhouette, not half-width."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);
for j in range(3):
 f=p/f'SM_Fronds{j}.bin';_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18));uv=a[:,10:12];mask=uv[:,0]==0
 # Detect a new UV island whose first cross section traverses 0 to 1.
 ids=np.flatnonzero(mask&(uv[:,1]==0));good=ids[ids+2<nv];idx=good[(uv[good+1,1]==.5)&(uv[good+2,1]==1)&(uv[good+1,0]==0.)]
 print('frond',j,'folded rachilla count',len(idx));assert 1200<len(idx)<4600,'unfolded two-vertex blades'
 offsets=np.arange(21);patch=a[idx[:,None]+offsets];ends=patch[:,-3:,:3].mean(1);starts=patch[:,:3,:3].mean(1);length=np.linalg.norm(ends-starts,axis=1);mid=patch[:,6:9,:3]
 w=np.linalg.norm(mid[:,0]-mid[:,2],axis=1);ridge=np.linalg.norm(mid[:,1]-.5*(mid[:,0]+mid[:,2]),axis=1);wp=np.linalg.norm(patch[:,-1,:3]-patch[:,-3,:3],axis=1)
 print('pinna median width, fold and tip ratio, length p05/50/95',np.round([1000*np.median(w),1000*np.median(ridge),np.median(wp/w),*np.percentile(length,[5,50,95])],3))
 assert .028<np.median(w)<.048 and .001<np.median(ridge)<.008 and np.median(wp/w)<.21 and np.percentile(length,5)<.44 and np.percentile(length,95)>.86
 assert np.mean(patch[:,0,17]<patch[:,-1,17])>.92,'wind exceeds terminal at the joint'
