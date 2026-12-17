"""The nested shore patch must share one continuous manifold, with no
exposed edge or inverted triangles where it rejoins the ocean."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);f=p/'SM_Sea.bin';_,n,t,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));tri=np.memmap(f,'<u4',mode='r',offset=16+n*72,shape=(t,3));assert tri.max()<n and np.bincount(tri.ravel(),minlength=n).min()>=1
zone=np.all((abs(a[:,0])<13.)[tri]&(a[:,12][tri]>-8.)&(a[:,12][tri]<1.99),axis=1);ix=tri[zone];xy=a[ix,:2];e=xy[:,1]-xy[:,0];h=xy[:,2]-xy[:,0];area=e[:,0]*h[:,1]-e[:,1]*h[:,0]
assert np.min(area)>1.e-7 and np.all(a[ix[:,0],5]>.975),'folded or reversed surface'
inner=(abs(a[:,0])<11.)&(a[:,12]>-6.38)&(a[:,12]<1.55)
assert np.sum(inner)>200000,'missing nested surface at the feet'
edges=ix[:,[0,1,1,2,2,0]].reshape(-1,2);sel=inner[edges].any(1);links=edges[sel];code=links.min(1).astype('u8')*n+links.max(1);_,counts=np.unique(code,return_counts=True)
print('Local near cells, checked edges, area cm2 p1/99:',np.sum(inner),len(counts),np.percentile(area*5.e3,[1,99]))
assert np.all(counts==2),'T intersection or double coplanar surface'
