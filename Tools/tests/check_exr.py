"""A 1000-nit panel for sun/shade review is not the same thing as an HDR monitor.
Measure actual decoded EXRs and assert their scene-referred values in addition to video.
"""
from pathlib import Path
import sys,OpenEXR,numpy as np
p=Path(sys.argv[1]);
with OpenEXR.File(str(p)) as f:
    a=f.channels()['RGB'].pixels;h=f.header()
    assert np.isfinite(a).all() and a.dtype==np.float32 and h['uePreExposure']>0 and 'chromaticities' in h
    Y=a@np.array([.212639,.715169,.072192],dtype='f'); positive=Y[Y>0.]
    assert positive.size>.985*Y.size and np.max(Y)>20000. and np.median(Y)>100
    p=np.percentile(positive,[.1,1,50,99,99.9,100]);print(a.shape,'Y(.1%,1%,50%,99%,99.9%,100%)',np.round(p,2),'max-to-median EV', np.log2(p[-1]/p[2]))
