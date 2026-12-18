"""Measured fit: the shallow-water lower unit, skeg, wheel and screw are real geometry."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);v,t=load(p/'SM_LaunchLagoonGear.bin' if (p/'SM_LaunchLagoonGear.bin').exists()else p/'SM_LaunchMotor.bin');h=v[:,:3]+[-1.903,0.,.42]
assert abs(h[:,2].min()+.504)<.0002,'the deep unit still draws 631 mm'
assert np.allclose(h[np.argmin(h[:,2]),:2],[-2.299,0.],atol=.008)
base=Path(sys.argv[2]);other,f=load(base/'SM_LaunchMotor.bin');assert np.array_equal(f,t)
fixed=other[:,2]>-.19
# Normals and tangents on the .26 m shoulder ring also depend on the
# slope of the shortened housing. Nothing else above the leg may change.
assert np.array_equal(other[fixed,:3],v[fixed,:3]),'bracket or cowl shifted'
assert np.array_equal(other[fixed,9:],v[fixed,9:])
changed=~np.all(other[fixed]==v[fixed],axis=1)
assert changed.sum()==29 and np.allclose(v[fixed][changed,2],-.16)
assert np.abs(v[fixed,3:9]-other[fixed,3:9]).max()<.05
assert np.allclose(v[other[:,2]<-.525,2]-other[other[:,2]<-.525,2],.127,atol=.0001)
z=load(base/'SM_LaunchScrew.bin')[0][:,:3];z=z+[-2.404,0.,-.288];r=np.hypot(z[:,1],z[:,2]+.288).max()
assert .14<r<.18 and .288-r>.11 and h[:,2].min()<-.288-r-.039
print('gear draw 504 mm; prop radius and still-water tip depth m',r,.288-r)
