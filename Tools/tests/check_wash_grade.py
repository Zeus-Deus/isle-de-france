"""Angular cliff lips are intentional on the faces, not a recurrent sawtooth along the tread."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
from traverse import Thread
t=Thread();q=t.plan;p=Path(sys.argv[1]);peaks=[]
for m in sorted(p.glob('SM_SpurBed*.bin')):
    v,f=load(m);positions=v[:,:3].astype(float);x,y,z=np.moveaxis(positions[f],1,0)
    cr=np.cross(y-x,z-x);u=np.linalg.norm(cr[:,:2],axis=1)/cr[:,2];xy=(x+y+z)/3
    d,i=t.kd.query(xy[:,:2]);k=np.flatnonzero((d<7)&(d>1.3)&(t.gully[i]<.01)&(t.s[i]<1290.))
    if len(k):
        risk=np.percentile(u[k],[50,95,99,99.9,100]);peaks.append(risk);print(m.stem,risk.round(3))
assert len(peaks)==8
peaks=np.asarray(peaks)
assert np.max(peaks[:3,2])<1.38 and np.max(peaks[:,2])<2.1,'sharp needles on the shoulders'
