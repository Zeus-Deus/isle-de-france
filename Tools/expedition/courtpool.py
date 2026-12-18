"""One free surface downstream of the wet lock. The stair is continuous
under this surface. It starts behind the last offset baffle, not at a gate.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets,block,mesh


def build(lib):
    body=(Path(__file__).parent/'shaders'/'pool.hlsl').read_text(encoding='ascii')
    vertex=body.split('// Facets')[0]+'\nreturn float3(0.,0.,100.*poolHeight);'
    fields=dict(Point='Original',Clock='Time',PassageA='V:0,0,-1',PassageB='V:0,0,-1',
                PassageC='V:0,0,-1',PassageD='V:0,0,-1')
    lib.material('M_CourtPool',block('A quiet head of water',body,
        'Albedo Nrm Rough Spec Alpha Parallax Scatter Absorb Phase Bottom Glow',
        Grain='T_Patch',**fields),block('Small return from the stair',vertex,'Bend',**fields),kind='water',world_normal=True)
    # Use common vertices at the join to avoid cracks in the reflected scene.
    a=np.r_[np.linspace(71.93,79.18,62),np.linspace(79.18,86.05,60)[1:]]
    b=np.r_[np.linspace(-9.28,-3.73,39),np.linspace(-3.73,-.47,32)[1:],np.linspace(-.47,9.28,65)[1:]]
    x,y=np.meshgrid(a,b,indexing='ij');p=np.stack([x,y,np.zeros_like(x)],2).reshape(-1,3)
    f=mesh.grid(*x.shape);q=p[f].mean(1);f=f[(q[:,0]<=79.18)|((q[:,1]>=-3.73)&(q[:,1]<=-.47))]
    use,f=np.unique(f.ravel(),return_inverse=True)
    lib.add('SM_CourtPool','M_CourtPool',p[use],f.reshape(-1,3),uv=p[use,:2]*.63)


if __name__=='__main__':
    out=Assets(Path(sys.argv[1]));build(out);out.commit()
