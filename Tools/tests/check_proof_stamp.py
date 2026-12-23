"""A pair of bubbles isn't a maker's tool. Measure contiguous relief on the baked foot."""
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'expedition'),str(root/'tests')]
from assets import load
from check_bread_oven import underside


def bow(t):
    return (1-t)**2*[-39.,15.]+2*t*(1-t)*[-21.,-37.]+t*t*[21.,-4.]


def impressions(folder):
    v,i=load(folder/'SM_MarkedLoaf.bin')
    f=v[i,:3].astype(float)
    f=f[f[:,:,2].max(1)<.021]
    t=np.linspace(.13,.88,57)[:,None]
    points=bow(t)
    h=np.array([1000*underside(f,x*.001,y*.001) for x,y in points])
    assert h.min()>1.14,('two unrelated pinholes, broken web in mm',h.min(),points[h.argmin()])
    # The land on either side must remain raised. A depression under the
    # entire heel would be as misleading as drawing a connecting line on top.
    a=bow(t+.001)-bow(t-.001);normal=a[:,::-1]*[1.,-1.]/np.linalg.norm(a,axis=1)[:,None]
    rim=np.array([[1000*underside(f,x*.001,y*.001)for x,y in (points+side*7.9*normal)[9:-10]] for side in (-1,1)])
    assert rim.max()<.5,('lost the shoulders',rim.max())
    assert h.max()<3.35,('reinforcing bow should be shorter than either tooth',h.max())
    for x,y in ([24,-16],[29,-23],[36,-32]):
        assert underside(f,x*.001,y*.001)>.00165
    print('Continuous recessed bow, height mm',np.round([h.min(),h.max()],3),'two shoulders and trailing nick.')


if __name__=='__main__':impressions(Path(sys.argv[1]))
