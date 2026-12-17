"""Close bole audit. Confirm actual terminal rings, cap fan and uneven
cambium on the two lowest, visible tree-C snags. A lit hole isn't a cap.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'filao'))
from wood import Tree,C,unit
p=Path(sys.argv[1]);t=Tree(4809);t.native=True;t.scaffold(C)
with np.load(p/'SM_FilaoCBark.npz')as a:
    xyz,colour,tris,uv=[a[k]for k in ('p','c','t','uv')]
assert np.isfinite(xyz).all() and (colour[:,2]>.93).sum()>2400,'not enough torn cambium faces in saved material wedges'
ends=0
for start,path,sides,k in t.strokes:
    if k!='snag' or path[-1,2]>1.6:continue
    ends+=1;base=path[-1,:3];r=path[-1,3];axis=unit(base-path[-2,:3]);q=t.bark.parts[start+1][0]
    vertices,_,_,_,faces=t.bark.parts[start+2]
    assert len(vertices)>45 and len(faces)==len(vertices)-1 and len(q)>360,'funnel with too few segments'
    rim=vertices[:-1];axisoffset=(rim-base)@axis;offset=rim-base-axisoffset[:,None]*axis
    diam=np.linalg.norm(offset,axis=1)/r
    ash=(q-base)@axis/r
    assert np.std(diam)>.028 and np.ptp(axisoffset/r)>.078 and np.min(ash)<-.51,'regular pipe rather than splintered wood'
    # The actual exported cap must share the final edge, not just live in the generator.
    from scipy.spatial import cKDTree
    near=np.linalg.norm(xyz-base,axis=1)<r*2.7
    assert cKDTree(xyz[near]).query(vertices)[0].max()<1.e-5
    print('End grain arc points, lip span, irregularity, recessed depth',len(rim),np.ptp(ash).round(3),np.std(diam).round(3),np.min(ash).round(3))
assert ends==2
