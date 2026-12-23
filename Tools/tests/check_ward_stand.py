"""The third printer has no ledge. Follow its sockets to the floor, then test
that the upper bind, the inspected wash stitch and approach stay clear.
Usage: check_ward_stand.py COMPLETE_LIBRARY [STAND_DIRECTORY]
"""
from pathlib import Path
import sys,json,re
import numpy as np
from scipy.spatial.transform import Rotation
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load

art=Path(sys.argv[1]);trial=Path(sys.argv[2]) if len(sys.argv)>2 else art
src=(root/'Source/Morne/WardDesk.h').read_text()
match=re.search(r'constexpr double X=([-0-9.]+),Y=([-0-9.]+),Z=([-0-9.]+),Travel=([-0-9.]+);',src)
assert match
x,y,z,stroke=map(float,match.groups());assert abs(stroke-.76)<1.e-8
width=float(re.search(r'constexpr double FootWidth=([0-9.]+);',src).group(1))
manifest=json.loads((trial/'manifest.json').read_bytes())
models={m['name']:m for m in manifest['meshes']};name='SM_NightDesk'
assert name in models,'the pressure roll is hanging in the air under the intake'
record=models[name];assert record['mat']=='M_SurveyMetal' and not record['nanite'] and not record['collision']
base,tri=load(trial/record['file']);assert 1500<=len(tri)<51000 and np.isfinite(base).all()
points=base[:,:3].astype(float)
assert points[:,0].min()>105.83 and points[:,1].min()>.93 and points[:,1].max()<2.04
assert points[:,2].max()<z-.435
origin=np.array([x,y,z]);carbon,_=load(art/'SM_Carbon.bin');head=Rotation.from_euler('y',22,degrees=True).apply(carbon[:,:3])+origin
stand,_=load(art/'SM_CarbonStand.bin');posts=stand[:,:3]*[1.,width,1.]+origin
assert min(head[:,0].min(),posts[:,0].min())>105.83
assert posts[:,1].min()>.95 and posts[:,1].max()<2.01
for side in (-1,1):
    foot=np.array([x+.099,y+side*.457*width,z-.681]);assert np.min(np.linalg.norm(posts-foot,axis=1))<.015
    near=np.linalg.norm(points[:,:2]-foot[:2],axis=1)<.056
    assert near.any() and np.count_nonzero(near & (points[:,2]<-3.52))>4,'one of the trestles floats above the paving'
    assert np.count_nonzero(near & (abs(points[:,2]-foot[2])<.034))>=8,'unseated brass post'
# No shelf or crossing pipe in the corridor or Oren's swept space.
post,_=load(art/'SM_FreightPost.bin')
for model in (head,posts,points):
    assert model[:,1].max()<post[:,1].min()-.012
assert (points[:,2].min()<-3.52 and points[:,2].min()>-3.56)
print('Both pins have a foot on the floor, with the player and stair turn clear.')
