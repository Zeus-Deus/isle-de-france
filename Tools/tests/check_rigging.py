"""A moving outboard, instruments and stowable ladder must not remain welded to the shell."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);old=Path(sys.argv[2])
gear=['Lift','Motor','Compass','Needle0','Needle1','Needle2','Screw']
fixed=['','Wheel','Throttle','Case']
for name in fixed:
    f='SM_Launch'+name+'.bin';assert (p/f).read_bytes()==(old/f).read_bytes(),f
for name in gear:
    f='SM_Launch'+name+'.bin';assert (p/f).exists(),f+' is welded to the fitting mesh'
for name in ('RunningBoard','Telltale','LegCard'):
    a,t=load(p/('SM_'+name+'.bin'));assert len(t)>1000 and not np.isnan(a).any()
assert (p/'SM_LaunchFit.bin').read_bytes()!=(old/'SM_LaunchFit.bin').read_bytes()
# Deployed lower rungs sit at these contact points; fold around X, not Euler pitch.
v,_=load(p/'SM_LaunchLift.bin');mount=np.array([-.52,-1.255,.115]);deployed=v[:,:3]+mount
for z in (-.43,-.19,.05):
    row=deployed[(abs(deployed[:,0]+.52)<.232)&(np.abs(deployed[:,2]-z)<.031)]
    assert len(row)>40 and abs(row[:,2].max()-z-.021)<.004
raised=v[:,:3]*np.array([1.,-1.,-1.])+mount;assert raised[:,2].min()>.085
m=json.loads((p/'manifest.json').read_text())['meshes'];assert all(not x['collision'] and not x['nanite']for x in m if 'Launch' in x['name'])
print('Identical shell, wheel, case envelope and lever; seven articulations; board, card and needle; ladder clearance cm',round(100*raised[:,2].min(),2))
