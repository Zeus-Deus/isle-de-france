"""Packed water amplitude must be resolved at the footprint. A narrow bow
wave written to WPO but sampled by an 8 cm x 13 cm strip is effectively a
normal-map-only response. Test local mesh spacing and no extra offshore spread.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);f=p/'SM_Sea.bin';_,n,t,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
x,y,z=a[:,:3].T;edge=a[:,12];q=(abs(x)<9.)&(edge> -5.3)&(edge<.9);along=np.unique(x[q]);across=np.unique(edge[q]);dx,dy=np.diff(along),np.diff(across)
print('Number of vertices near the walk, 95th along and across cm, far count',q.sum(),np.round([100*np.percentile(v,95)for v in (dx,dy)],3),np.sum(edge< -9))
assert q.sum()>180000 and np.percentile(dx,95)<.027 and np.percentile(dy,95)<.031,'sparse water triangles under a moving boot'
assert np.sum(edge< -9)<1100000 and np.sum(edge< -1000)>10000
assert np.min(dx)>.001 and np.min(dy)>.001 and n<2250000,'overlay, sliver or runaway tessellation'
