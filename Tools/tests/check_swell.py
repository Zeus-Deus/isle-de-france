"""The visible offshore geometry must resolve the long swells without a wavy horizon.
Treat 1.6 m eye height as immutable. Keep the range and curvature of the outer sea.
"""
from pathlib import Path
import sys, numpy as np,json
p=Path(sys.argv[1]);file=p/'SM_Sea.bin'
_,n,t,_=np.fromfile(file,'<u4',4)
a=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18));assert n<1400000
# The wet strip is a separate, stitched lattice inside this same buffer.
# Test the whole offshore array, and let check_wave_join verify the seam.
offshore=a[a[:,12]<-8.];x=np.unique(offshore[:,0]);block=offshore.reshape(len(x),-1,18)
assert block.shape[:2]==(1680,452) and np.all(block[:,:,0]==x[:,None])
assert np.all(np.diff(block[:,:,12],axis=1)>.004) and np.isfinite(a).all()
for j in (-230.,-95.,0.,127.,234.):
    row=block[np.argmin(abs(x-j))];u=row[:,12];front=u+row[:,13]
    assert np.diff(u).min()>.004 and u.min()<=-11000 and row[0,2]<-8.5
    near=np.diff(u)[(front[:-1]<-24.)&(u[:-1]>-545.)];print('Cross-shore step in first offshore swells',j,len(near),round(near.max(),2))
    assert len(near)>=49 and near.max()<=7.1,'under-sampled deep-water wave groups'
mat=next(x for x in json.loads((p/'manifest.json').read_text())['materials'] if x['name']=='M_IndianOcean')
for b in mat['blocks']:
    assert all(t in b['code']for t in ('swellPacket','swellSlopeX','swellSlopeY')),'surface normals and geometry need the same offshore swell'
