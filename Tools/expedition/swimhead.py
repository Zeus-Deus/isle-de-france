"""One visible, mobile crown on the actual swimming pose. Never reissue the walking figure."""
from pathlib import Path
import sys
import numpy as np
import shirt,shadow


def build(lib):
    # The crown pivots about the midpoint of the eyes. Keep separate shoulder
    # and trunk normals in the visible garment rather than doubling it here.
    (bust,*head),_=shadow.sculpt(shirt.shape,[.105,.186,.221])
    p,t,uv,c=map(list,zip(*head));at=0
    for i,k in enumerate(p):
        t[i]=t[i]+at;at+=len(k)
    pts=np.vstack(p)-np.array([.146,0.,.737])
    assert np.allclose(pts[:,2].max(),.144,atol=.001) and pts[:,0].max()<.03
    lib.add('SM_SwimCrown','M_Stride',pts,np.vstack(t),uv=np.vstack(uv),c=np.vstack(c))
