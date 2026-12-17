"""Near-tree leaves: pegs welded by placement to static twigs, air between
jointed tips; resolve the axes in 3D without turning each one into a sail.
Validate the serialized vertices as they will be sent to the native importer.
"""
from pathlib import Path
import sys,numpy as np
from scipy.spatial import cKDTree
base=Path(sys.argv[1]);
def load(name):
    f=base/(name+'.bin');_,n,t,_=map(int,np.fromfile(f,'<u4',4));return np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18)),np.memmap(f,'<u4',mode='r',offset=16+72*n,shape=(t,3))
for tag in 'ABCD':
    p,tri=load('SM_Filao'+tag+'Leaf');b,_=load('SM_Filao'+tag+'Bark');z=p[:,2];a=p[:,17];uv=p[:,10:12];axis=np.ptp(uv[tri],axis=1).max(1)<.003
    # Test the lower crown of each species variant. For a tall individual
    # the woody pegs can begin above 6 m; do not lower them for this check.
    fine=p[np.unique(tri[axis]),:];root=p[(a<.015)&(abs(np.mod(uv[:,0]*4,1.)-.5)<.004)];low=z.min()+2.55
    print(tag,'pegs / slender triangles, max height, lower 2.55 m of sprays',len(root),sum(axis),z.max(),len(fine[fine[:,2]<low]))
    assert len(root)>1850 and axis.sum()>68000 and len(fine[fine[:,2]<low])>14000,'few physical sprays or wind moves the entire attachment'
    delta=cKDTree(b[:,:3]).query(root[:,:3])[0];print('Stem to wood nearest vertex p50/95/99, mm',np.round(np.percentile(delta,[50,95,99])*1000,1));assert np.median(delta)<.049 and np.percentile(delta,99)<.19
    assert (a>.74).mean()>.08 and tri.max()<len(p) and len(tri)<365000
    f=p[tri[axis],:3];short=np.linalg.norm(f[:,1]-f[:,0],axis=1);short=np.minimum(short,np.minimum(np.linalg.norm(f[:,2]-f[:,0],axis=1),np.linalg.norm(f[:,1]-f[:,2],axis=1)))
    assert .00049<np.median(short)<.0020 and np.mean(short<.00115)>.32,'branchlet width is coarse'
    long=p[tri[~axis],:3];side=np.linalg.norm(long[:,1]-long[:,0],axis=1);print('Broad-geometry first edge p95 cm',round(float(np.percentile(side,95))*100,2));assert np.percentile(side,95)<.21,'flat broad triangle facet'
