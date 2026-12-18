"""An invisible track is a failure even if its centre samples are navigable.
Test both flanks directly against the local tread; limit hidden trenches.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from escarpment import Ridge,BROW,DEEP
r=Ridge(Path(sys.argv[1]));t=r.route;q=t.points
x=q[-1,:2]+(DEEP[:2]-q[-1,:2])*np.linspace(0,.71,1536)[:,None]
h=r.bed(x)[0];limit=BROW[2]+1.4+(DEEP[2]-BROW[2]-1.4)*np.linspace(0,.71,len(x))
assert min(limit-h)>.42,('World hides B sight line',min(limit-h))
for radius in [1.9,3.,4.7,7.,12.,18.]:
    g=np.array([r.bed(q[:,:2]+d*t.right*radius)[0]-q[:,2]for d in (-1,1)])
    mask=(np.arange(len(q))<len(q)-75)&(q[:,1]>18)&(t.gully<.2)
    over=np.maximum(0,np.min(g[:,mask],axis=0));steep=abs(g[:,mask])
    print('Flank',radius,'p95 both walls, absolute p98, highest double wall', np.round([np.percentile(over,95),np.percentile(steep,98),over.max()],2))
    assert np.percentile(over,95)<radius*.51 and over.max()<radius*1.72
    assert np.percentile(steep,98)<radius*1.62
print('Traversable banks and clear view B')
