"""Avoid an unmodulated, uniform stretch or yellow ivory in primary app lighting."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);v,t=load(p/'SM_EdgeGrip.bin');skin=v[v[:,12]==5];print('Skin 50/95 percent',np.round(np.percentile(skin[:,14:17],[50,95],axis=0),3))
assert .153<np.median(skin[:,14])<.271 and np.ptp(skin[:,15])>.069
assert np.std(skin[:,17])>.027
# No accidental holes in the inside of a curled knuckle: every topological
# edge in the carved palm is used twice. Plates remain open at the cuticle.
f=t[np.all(v[t,12]==5,axis=1)];e=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]),axis=0);u,n=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
assert n.min()==n.max()==2
print('Closed sculpt and boot-matched daylight skin')
