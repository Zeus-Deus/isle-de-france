"""Diagnose needle faces and flipped smoothing on the climbing surface after export.
Use area-weighted counts as well: sliver-only faults and large inversions differ.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1])
for i in range(3):
    v,f=load(p/f'SM_Pitch{i}.bin');g=v[f,:3].astype(float);e=np.roll(g,1,1)-g;d=np.linalg.norm(e,axis=-1)
    u=np.cross(e[:,0],e[:,1]);a=np.linalg.norm(u,axis=-1);assert a.min()>1e-10
    r=d.max(1)**2/a
    face=u/a[:,None];dots=np.min((v[f,3:6]*face[:,None,:]).sum(2),axis=1)
    print(i,'inward ratio',np.mean(dots<-.01),'inward area m²',a[dots<-.01].sum()*.5,'aspect p99, max',np.percentile(r,[99,100]))
    assert np.mean(dots<-.01)<.001 and a[dots<-.01].sum()<.012,'faces oppose normal field'
    assert np.percentile(r,99)<26 and max(r)<200,'needle faces at top transfer'
    # The corridor above the final raised step must admit a shoulders-wide
    # passage. X runs towards the upper foot rest. Allow the top tread itself.
    b=np.loadtxt(p/f'pitch{i}.csv',delimiter=',',skiprows=1);z=b[-1,2]
    x,y,h=v[:,:3].T
    intrude=(abs(y)<.143)&(h>z+.16)&(x>z*.296+.22)
    assert not intrude.any(),('blocked exit',v[intrude,:3].min(0),v[intrude,:3].max(0))
