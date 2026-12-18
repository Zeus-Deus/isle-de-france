"""Check isolated head-centred transfer against the original sculpt. UE turns its own light."""
from pathlib import Path
import sys,numpy as np
sys.path[:0]=[str(Path(__file__).parents[1]/'expedition'),str(Path(__file__).parents[1]/'coast')]
from assets import load
p=Path(sys.argv[1]);q=Path(sys.argv[2]);target=q/'SM_SwimCrown.bin';assert target.is_file(),'no isolated prone cranium'
v,t=load(target);b,a=load(p/'SM_ShadowBust.bin');assert len(v)>2200 and len(v)<len(b) and len(t)>5600
assert np.allclose(v[:,:3]+[.146,0.,.737],b[-len(v):,:3],atol=2.e-6)
assert np.array_equal(a[-len(t):]-int(len(b)-len(v)),t)
assert np.max(v[:,0])<.03 and np.min(v[:,0])>-.276 and np.min(v[:,2])>-.138 and np.max(v[:,2])<.149
print('Crown matches the original',len(t),'faces exactly, moved to eye coordinates. No upright torso in the swim proxy.')
