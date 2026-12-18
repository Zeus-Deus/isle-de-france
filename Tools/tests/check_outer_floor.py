"""The visible beach currently rises again at the obsolete inner reef.
The survey launch needs a continuous navigable bottom, not an extra layer.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
from terrain import coast
from scipy.spatial import cKDTree
source,root=map(Path,sys.argv[1:]);name='SM_Strand' if (root/'SM_Strand.bin').is_file() else 'SM_Beach'
a,t=load(root/(name+'.bin'));base,index=load(source/'SM_Beach.bin');assert np.array_equal(t,index)
assert np.array_equal(a[:,:2],base[:,:2]) and np.array_equal(a[:,10:],base[:,10:])
near=base[:,12]>-34.
print('west control vertices',near.sum());assert near.sum()>500000 and np.array_equal(a[near],base[near])
data=a[(a[:,12]<-34.)&(a[:,0]>-797)&(a[:,0]<180)];inner=data[(data[:,12]<-110.)&(data[:,12]>-300.)]
print('retired bar at highest point',float(np.max(inner[:,2])));assert inner[:,2].max()<-17.,'second reef blocks the passage'
assert np.max(np.abs(np.linalg.norm(data[:,3:6],axis=1)-1.))<.002
assert np.max(np.abs(np.linalg.norm(data[:,6:9],axis=1)-1.))<.002
assert np.max(np.abs(np.sum(data[:,3:6]*data[:,6:9],axis=1)))<.003
bank,nt=load(root/'SM_OuterBank.bin');assert np.all(np.isfinite(bank))
start=np.array([45.75,-7.2]);cross=np.array([-445.,-761.]);h=np.linspace(0.,1.,6800)[:,None];xy=start+h*(cross-start);xx=xy[:,0];yy=xy[:,1];dist=coast(xx)-yy
mask=(dist>32.)&(dist<128.);q=xy[mask]
# A second line of exposed water would show through a gap at the transfer.
from scipy.interpolate import LinearNDInterpolator
z=[]
for m in (a,bank):
 ok=(m[:,0]>-89)&(m[:,0]<90)&(m[:,1]>-164)&(m[:,1]<-18);samples=m[ok,:3].astype('d')
 I=LinearNDInterpolator(samples[:,:2],samples[:,2],fill_value=-1000.);z.append(I(q))
z=np.maximum(*z);print('bed on transfer (m)',np.round([z.min(),z.max(),abs(np.diff(z)).max()],3))
assert -5.8<z.min() and z.max()<-.59 and abs(np.diff(z)).max()<.22
