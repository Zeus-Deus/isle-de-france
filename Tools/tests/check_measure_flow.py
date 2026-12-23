"""The water must go somewhere. Check the physical split, not an event name.
Test each configuration of the sheet, the hinge and the basins in local metres.
"""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

folder=Path(sys.argv[1]);book=json.loads((folder/'manifest.json').read_text())
meshes={v['name']:v for v in book['meshes']};mats={v['name']:v for v in book['materials']}
channels=['Chute','Runout','Filch','Sump','GaugePond']
assert 'SM_Filch' in meshes and 'SM_Flap' in meshes,'the fourth delivery has only one way down'
assert 'M_MeterWater' in mats
node,=mats['M_MeterWater']['blocks']
assert node['inputs']['Strike']=='S:0' and node['inputs']['Sink']=='S:0'
assert 'Glow' not in node['outputs'] and 'Nrm' in node['outputs']


def shape(tag):
    info=meshes['SM_'+tag]
    assert info['mat']==('M_MeterWater' if tag in channels else 'M_Spillway')
    v,t=load(folder/info['file']);f=v[t,:3].astype(float)
    assert not info['nanite'] and np.unique(t).size==len(v) and np.isfinite(v).all()
    norm=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
    assert (np.einsum('ijk,ik->ij',v[t,3:6],norm)>0.).all(),tag
    return v[:,:3].astype(float),f


chute,run,theft,pond,gauge=[shape(name)[0]for name in channels]
flap,_=shape('Flap');lines,pipe=shape('Clockwork')
assert len(lines)>700 and lines[:,2].max()>2.9 and lines[:,0].min()>105.43
mouths=(-6.197,-5.854,-5.511,-5.168)
assert chute[:,2].max()>1.74 and 1.235<chute[:,2].min()<1.25
assert (abs(chute[:,1])<.095).all() and (abs(run[:,1])<.061).all()
assert .692<run[:,2].min()<.752 and 1.24<run[:,2].max()<1.27
assert np.linalg.norm(chute[chute[:,2]<1.253].mean(0)-run[run[:,2]>1.24].mean(0))<.035
assert (pond.min(0)>[105.54,-.15,-.012]).all() and (pond.max(0)<[105.962,.15,.014]).all()
assert np.ptp(pond,axis=0)[0]>.373 and np.ptp(pond,axis=0)[1]>.255
assert .21<np.linalg.norm(gauge[:,:2]-[105.978,-4.718],axis=1).max()<.224
# The stolen flow starts under the fourth and lands inside the second.
assert tuple(theft[:,1].min()<v<theft[:,1].max() for v in mouths)==(False,True,True,True)
heel=theft[theft[:,2]<.92];assert len(heel) and .684<heel[:,2].min()<.752
assert np.all(abs(heel[:,1]-mouths[1])<.08) and heel[:,0].min()>105.55
assert np.linalg.norm(chute[chute[:,2]<1.253].mean(0)+[0,mouths[3],0]-theft[theft[:,2]>1.241].mean(0))<.04
for i in np.linspace(mouths[1]+.065,mouths[3]-.105,27):
    wet=theft[abs(theft[:,1]-i)<.022]
    assert len(wet)>8 and wet[:,0].max()<105.57 and wet[:,2].min()>1.044
    assert abs(wet[:,2].mean()-(1.113+.097*(i-mouths[1])))<.017
# A physically separate paddle: when parked, the stream misses the brass.
pivot=np.array([105.536,-5.168,1.176])
minimum=np.inf
for angle in np.linspace(0,79,80):
    t=np.radians(angle);c,s=np.cos(t),np.sin(t)
    pose=flap@np.array([[c,0,s],[0,1,0],[-s,0,c]])+pivot
    leaf=pose[abs(pose[:,1]-pivot[1])<.064]
    minimum=min(minimum,leaf[:,0].min())
    assert pose[:,0].min()>105.431 and pose[:,2].max()<1.344
    if angle==0:assert leaf[:,0].max()>105.627 and leaf[:,2].max()>1.214
    if angle==79:assert leaf[:,0].max()<105.565
assert 105.43<minimum<105.536,minimum
print('Mouth to receiver, fourth to second, four discrete pools, pond and 80 paddle poses passed.')
