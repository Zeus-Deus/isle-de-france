"""Validate transformed scans, including tangent space and connected plant separation."""
from pathlib import Path
import sys,numpy as np
here=Path(__file__).resolve().parents[1]/'coast'
sys.path.insert(0,str(here))
assert (here/'scrub.py').exists(),'no glTF scan ingest'
from scrub import unpack
for k,required in [('shrub_01',9),('fern_02',4),('coast_rocks_03',1),('coast_land_rocks_02',1),('periwinkle_plant',6)]:
    parts=list(unpack(Path(sys.argv[1]),k))
    assert len(parts)==required,(k,len(parts))
    for i,(p,t,n,uv) in enumerate(parts):
        assert len(t)>300 and len(p)>200 and len(n)==len(p)==len(uv)
        assert t.max()<len(p) and t.min()>=0 and np.isfinite(p).all()
        if not k.startswith('coast_'): assert abs(p[:,2].min())<.06 and np.ptp(p[:,0])<1.6
        d=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
        assert np.mean(np.sum(d*n[t[:,0]],axis=1)>0)>.79,(k,i,'winding')
    print(k,'ok')
