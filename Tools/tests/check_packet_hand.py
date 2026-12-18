"""A positive signed surface test on all five plates, and a read-safe facing-page grip."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);v,t=load(p/'SM_PacketHand.bin');groups=np.split(v[v[:,12]==6],5)
for i,r in enumerate(groups):
    n=np.mean(r[:,3:6],axis=0);assert (n[0] if i<4 else -n[0])>.72,('plate faces into finger',i,n)
    pts=r[:,:3]*1000
    assert 8<np.max(np.ptp(pts,axis=0))<22
    assert np.std(r[:,14])>.036
skin=v[v[:,12]==5];front=skin[(skin[:,0]<-.008)&(skin[:,2]>-.095)]
assert np.min(front[:,1])>.125,('thumb erases writing',np.min(front[:,1]))
assert np.max(front[:,1])<.217 and np.ptp(front[:,1])>.033
print('Five outward nail surfaces and facing thumb intrusion mm',round(float((.165-np.min(front[:,1]))*1000),2))
