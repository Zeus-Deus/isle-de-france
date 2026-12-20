"""Prove the repair fits the gate and gives the animal continuous support."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

art=Path(sys.argv[1]);book=json.loads((art/'manifest.json').read_text())
items={r['name']:r for r in book['meshes']}
for name in ['SM_WarmRail','SM_RailAnt']:
    assert name in items,('missing',name)
    assert items[name]['mat']=='M_FieldTimber'
    assert not items[name]['collision'] and not items[name]['nanite']
    v,t=load(art/items[name]['file']);assert np.isfinite(v).all() and len(np.unique(t))==len(v)
    assert np.all(t<len(v));a,b,c=v[t,:3].transpose(1,0,2)
    assert np.all((np.cross(b-a,c-a)*v[t,3:6].mean(1)).sum(1)>0.),name
    if name=='SM_RailAnt':
        assert .006<np.ptp(v[:,0])<.015 and np.min(v[:,2])>-.00016 and np.max(v[:,2])<.005
        assert len(t)>240
    else:wood=v[t,:3].astype(float)

def heights(mesh,x,y):
    a,b,c=mesh.transpose(1,0,2);u=b-a;v=c-a;d=np.array([x,y])-a[:,:2]
    cross=lambda p,q:p[:,0]*q[:,1]-p[:,1]*q[:,0]
    det=cross(u,v);ok=abs(det)>1.e-14
    a,u,v,d,det=(part[ok] for part in (a,u,v,d,det))
    f=cross(d,v)/det;g=cross(u,d)/det
    j=(f>=-1.e-6)&(g>=-1.e-6)&(f+g<=1.000001)
    return a[j,2]+u[j,2]*f[j]+v[j,2]*g[j]

# Millimetres matter at this scale. Both ends must have space for a whole
# 78 mm tail swinging around the body, even on the way out of the shade.
for u in np.linspace(-.477,.477,49):
    for v in np.linspace(-.089,.089,13):
        z=heights(wood,u,v)
        assert len(z) and np.min(np.abs(z))<.00003,(u,v,'unsupported')
        assert not np.any((z>.00003)&(z<.016)),('obstruction',u,v,z)
        if abs(u)<.28:assert np.max(z)<.00003
        if abs(u)>.30:assert .017<np.max(z)<.06
if len(sys.argv)>2:
    gate=Path(sys.argv[2]);v,t=load(gate/'SM_FieldGate.bin')
    # +X along the old fixed cross-member, +Y down the board, +Z to sea.
    mount=v[t,:3].astype(float)-np.array([-.159,1.77,.895]);mount=mount[:,:,[1,2,0]]*[1.,-1.,-1.]
    for x in (-.43,-.14,.19,.433):
        z=heights(mount,x,0.);assert -.048<max(z)<-.019,(x,z)
        w=heights(wood,x,0.);assert min(w)<=max(z) and min(w)>-.054,(x,w,z)
print('Both refuge pockets clear. Sill, toe plane and ant checked.')
