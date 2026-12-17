"""Visible linen arms: check the posed asset rather than trusting its name.
Tailor.x=1 woven sleeve, 5 skin, 6 keratin, 7 stitch. Positions are local
metres, +X forward, +Y outside on right. Mirror left at the shoulder.
"""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);f=p/'SM_ShadowArm.bin';_,n,t,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));tri=np.memmap(f,'<u4',mode='r',offset=16+n*72,shape=(t,3))
assert tri.max()<n and tri.min()>=0 and np.isfinite(v).all()
xyz=v[:,:3].astype(float);x,y,z=xyz.T;tag=np.rint(v[:,12]);cloth=tag==1;flesh=tag==5;nails=tag==6;thread=tag==7
print('Visible sleeve, warm forearm, nail, seam vertices',*[int(a.sum()) for a in (cloth,flesh,nails,thread)])
assert cloth.sum()>3600 and flesh.sum()>5500 and nails.sum()>=240 and thread.sum()>550,'only a shadow, no material-separated lower arm'
assert np.ptp(v[flesh,14])>.08 and np.median(v[flesh,14])>1.3*np.median(v[flesh,15]) and .31<np.median(v[flesh,17])<.7
assert np.min(z[cloth])<-.38 and np.min(z[cloth])>-.54 and np.max(z[flesh])>np.min(z[cloth]) and np.max(z[flesh])<-.28
assert np.sum(np.ptp(tag[tri],axis=1)>0)==0,'interpolated skin across the cuff'
# Cross-section where the fingers have separated: four distinct connected
# fingers, staggered ends, dorsal nails and a forward-facing shorter thumb.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
edges=tri[:,[0,1,1,2,2,0]].reshape(-1,2);g=coo_matrix((np.ones(len(edges)),edges.T),shape=(n,n)).tocsr();_,parts=connected_components(g,directed=False)
sets=[xyz[parts==i] for i in np.unique(parts[nails])];assert len(sets)==5,'five nail beds'
# Outward normal on the dorsal shell, including the curled distal joints.
# Back-facing polygons vanish completely in the actual one-sided material.
dorsal=np.array([v[parts==i,4].mean() for i in np.unique(parts[nails])]);print('Nail dorsal Y normals:',dorsal.round(3))
assert dorsal.min()>.15,'back-facing nails'
ends=np.array([p.mean(0) for p in sets]);print('Nail centres mm',np.round(1000*ends,1));assert np.ptp(ends[:,0])>.066 and np.ptp(ends[:,2])>.033
# The wrist and digit roots are a single closed skin. Measure the four
# independent tips by cutting that surface at the same hand station.
distal=flesh&(z<-.65);count,labels=connected_components(g[distal][:,distal],directed=False)
assert count==4 and np.ptp([z[distal][labels==i].min() for i in range(count)])>.016
assert np.ptp(z)<.83 and np.ptp(z)>.735 and (abs(z+.515)<.012).sum()>120
assert .045<np.ptp(y[flesh&(abs(z+.5)<.013)])<.072
assert np.isfinite(v).all() and np.max(abs(np.linalg.norm(v[:,3:6],axis=1)-1))<.001 and t<97000
print('Anatomy, material boundaries and wrist dimensions verified; review the animated view separately.')
