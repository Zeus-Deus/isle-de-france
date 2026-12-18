"""Independent section check on the encoded hook. Keep every bearing point,
allow finger webbing below the cut, require four distinct proximal digits."""
from pathlib import Path
import sys,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
base,after=map(Path,sys.argv[1:]);v,t=load(after/'SM_EdgeGrip.bin');r,_=load(base/'SM_EdgeGrip.bin')
skin=lambda u:u[u[:,12]==5,:3]*1000
for title,mask in [('forearm collar',lambda p:p[:,2]<0.),('load',lambda p:(p[:,2]<97.2)&(p[:,0]>18.))]:
 a,b=skin(r),skin(v);prior=a[mask(a)];new=b[mask(b)]
 print(title,len(prior),len(new));assert len(prior)>100 and np.array_equal(prior,new)
p=v[:,:3]*1000;selected=(v[:,12]==5)&(p[:,2]>99.5)&(p[:,0]<31.)
e=t[:,[0,1,1,2,2,0]].reshape(-1,2);e=e[selected[e].all(1)];ix=np.unique(e);edges=np.searchsorted(ix,e)
count,groups=connected_components(coo_matrix((np.ones(len(e)),edges.T),shape=(len(ix),len(ix))),directed=False)
sizes=np.bincount(groups);print('Visible sections',sizes);assert count==4 and min(sizes)>900,'bridged proximal fingers'
centres=sorted(np.median(p[ix[groups==i],1])for i in range(count));assert np.min(np.diff(centres))>12.
for key in ('SM_ReachSleeve','SM_LoadArm','SM_Jackline','SM_Runner'):
    assert (base/(key+'.bin')).read_bytes()==(after/(key+'.bin')).read_bytes()
