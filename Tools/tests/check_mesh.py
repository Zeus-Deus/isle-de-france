"""Exercise the shared mesh writer: positions, UVs and tangent basis must stay coherent."""
from pathlib import Path
import sys, tempfile
import numpy as np
here=Path(__file__).resolve().parents[1]/'coast'
sys.path.insert(0,str(here))
assert (here/'mesh.py').exists(),'missing portable mesh conversion'
from mesh import encode
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'unit.bin'
    points=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0]])
    uv=points[:,:2]; idx=np.array([[0,1,2],[2,1,3]])
    for sign in [1,-1]:
        encode(p,points,idx,uv=uv*[1,sign])
        assert np.fromfile(p,'<u4',4).tolist()==[0x314d5349,4,2,0]
        v=np.fromfile(p,'<f4',4*18,offset=16).reshape(4,18)
        assert np.allclose(v[:,:3],points) and np.allclose(v[:,3:6],[0,0,1])
        assert np.allclose(v[:,6:10],[1,0,0,sign]) and np.allclose(v[:,10:12],uv*[1,sign])
        assert np.allclose(v[:,14:18],1)
        assert np.array_equal(np.fromfile(p,'<u4',offset=16+4*72).reshape(-1,3),idx)
    try: encode(p,points,idx+4,uv=uv)
    except (ValueError,AssertionError): pass
    else: raise AssertionError('bad indices accepted')
print('Mesh format, tangent handedness and corrupt index check passed')
