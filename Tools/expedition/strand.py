"""Expedition-only bottom: withdraw the old offshore cut behind the new bed.

The original opaque waterline is welded to a many-kilometre shore mesh. Keep
positions, indices, the wind/up vector and all material attributes bit-exact
near shore. Derive a separate LEMURIA mesh; never overwrite SM_Beach.
"""
from pathlib import Path
import sys,struct
import numpy as np
from assets import Assets,load,mesh
from terrain import smooth

def strand(lib,reference):
    v,t=load(reference/'SM_Beach.bin');out=np.array(v);dist=-v[:,12];far=dist>=34.
    # Submerge gently through the ramp. The outer survey starts low at -39 m,
    # becomes authoritative by -85 m, and carries its own chart into the deep.
    # Don't create an extra trench or any coincident layers at the handoff.
    d=dist[far];z=v[far,2];z=z-.98*smooth(38.,80.,d)
    z-=18.4*smooth(87.,110.,d)+182.*smooth(112.,226.,d)
    out[far,2]=z
    # Recompute only the changed surface, sharing its first ring of triangles
    # with the original. UV0 is in world XY metres throughout the outer bank.
    cells=t[far[t].any(1)];p=out[:,:3]
    n=mesh.unit(mesh.accum(len(out),cells,np.cross(p[cells[:,1]]-p[cells[:,0]],p[cells[:,2]]-p[cells[:,0]])))[far]
    assert np.min(n[:,2])>.002
    out[far,3:6]=n
    out[far,6:9]=mesh.unit(np.column_stack((n[:,2],np.zeros(len(n)),-n[:,0])))
    with (lib.d/'SM_Strand.bin').open('xb') as f:
        f.write(struct.pack('<IIII',0x314d5349,len(out),len(t),0));out.tofile(f);t.tofile(f)
    lib.mesh('SM_Strand','M_Calcite',True,False)

if __name__=='__main__':
    a=Assets(sys.argv[1]);strand(a,Path(sys.argv[2]));a.commit()
