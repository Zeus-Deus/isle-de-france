"""A visible cheek over a drop must terminate in solid basalt, not open sections.
Count exposed boundary edges of independent pieces above each exit."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1])
for j in range(3):
    v,f=load(p/f'SM_Pitch{j}.bin');b=np.loadtxt(p/f'pitch{j}.csv',delimiter=',',skiprows=1)
    t=f[v[f,2].max(1)>b[-1,2]+.16];e=np.c_[t.ravel(),np.roll(t,1,1).ravel()];u,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    open_edges=v[u[n==1],:3].mean(1);x,y,z=open_edges.T
    inside=(abs(y)<.56)&(z>b[-1,2]+.25)&(x-.296*z<.6)
    print(j,'open lip edges',inside.sum(),'worst boundary',np.min(abs(y[inside])) if np.any(inside) else '-')
    assert not inside.any() and n.max()==2, 'exposed ribbons above mantel'
