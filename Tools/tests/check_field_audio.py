"""Check local sound assets are stereo PCM16, not compressed web pages."""
from pathlib import Path
import sys,numpy as np
base=Path(__file__).resolve().parents[2]/'Content/Field'
for k in ('Swash','Filao','Wade','Grit'):
    p=base/(k+'.pcm');assert p.exists(),p.name
    t=np.fromfile(p,'<i2').astype('f').reshape(-1,2)/32768
    assert len(t)>48000*2 and np.isfinite(t).all() and np.abs(t).max()<1
    assert .012<t.std()<.27
    print(k,'seconds',len(t)/48000,'peak',round(float(np.max(abs(t))),3),'RMS',round(float(t.std()),4))
