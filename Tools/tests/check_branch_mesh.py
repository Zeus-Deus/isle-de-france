"""Reject a garden that fits a spreadsheet but not the saved return and walking body."""
from pathlib import Path
import sys,json
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text())
meshes={m['name']:m for m in plan['meshes']};shapes={}
for name,item in meshes.items():
    if not name.startswith('SM_DryGarden') and name not in ('SM_Returns','SM_Dresser','SM_Quays','SM_Cistern'):continue
    v,t=load(p/item['file']);f=v[t,:3].astype(float);a,b,c=f.transpose(1,0,2)
    n=np.cross(b-a,c-a);areas=np.linalg.norm(n,axis=1);assert areas.min()>1.e-11,(name,areas.min())
    cosine=((n/areas[:,None])[:,None,:]*v[t,3:6]).sum(2)
    assert np.isfinite(v).all() and (cosine>0.).all(),(name,'face normals',cosine.min())
    assert np.unique(t).size==len(v) and not np.ptp(v[t,17],axis=1).any(),name
    # The unit-length suspension is attached to the top of the moving leaf.
    if name=='SM_DryGardenLift':f[:,:,2]=2.55+f[:,:,2]*(5.48-2.55)
    shapes[name]=f
body=shapes['SM_DryGardenBody'];assert len(body)>26000 and 'SM_Returns' in shapes
water=shapes['SM_DryGardenFlow'];salt=shapes['SM_DryGardenSalt'];grip=shapes['SM_DryGardenHandle']
# Standing pressure ports and the existing scuba power grip use the same
# 64 mm ceramic barrel. The loaded fingers need clearance behind it.
assert .43<np.ptp(grip[:,:,2])<.54 and np.ptp(grip[:,:,1])<.10
assert .22<grip[:,:,0].max()<.34 and grip[:,:,0].min()>-.065
assert np.max(salt[:,:,2])<1.17 and np.min(salt[:,:,2])>.37
assert np.min(water[:,:,2])>.32 and np.ptp(water[:,:,2])>.055
for y in (1.43,-4.62):
    # Turn around the spindle, not the lower corner of a temporary box.
    for roll in np.linspace(0,np.radians(44),23):
        x,j,k=grip.reshape(-1,3).T
        moving=np.column_stack([97.70-x,y-np.cos(roll)*j-np.sin(roll)*k,1.54-np.sin(roll)*j+np.cos(roll)*k])
        assert moving[:,0].max()<97.80 and moving[:,2].min()>1.20
        assert moving[:,0].min()<97.44 and moving[:,0].min()>97.37
leaf=shapes['SM_DryGardenShutter'];street=shapes['SM_DryGardenStreet']
assert np.min(leaf[:,:,2])<.32 and np.max(leaf[:,:,2])>2.44
assert np.min(leaf[:,:,2])+2.49>2.44
assert np.min(street[:,:,2])>.49 and np.max(street[:,:,2])-.27<.29
static=np.concatenate([f for k,f in shapes.items() if not k.endswith(('Handle','Shutter','Street'))])
lo=static.min(1);hi=static.max(1)
# A conservative swept box to include the cylinder, fins and head. Grate
# water and the lifting leaf have dedicated closed/open tests below.
def clear(x,X,y,Y):
    hit=(lo[:,0]<X)&(hi[:,0]>x)&(lo[:,1]<Y)&(hi[:,1]>y)&(lo[:,2]<2.44)&(hi[:,2]>.37)
    assert not hit.any(),(x,X,y,Y,lo[hit][:3],hi[hit][:3])
clear(97.84,98.66,-6.69,5.61)
clear(98.24,101.78,-6.69,-5.95)
clear(98.25,101.79,-2.37,-1.63)
clear(101.04,101.78,-6.31,-2.)
# Cast vertical rays into real triangles, not just projected box extents.
def floor(x,y):
    mask=(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)&(lo[:,2]<.36)
    a,b,c=static[mask].transpose((1,0,2));u,v=b-a,c-a;d=np.array([x,y])-a[:,:2]
    cross=lambda p,q:p[:,0]*q[:,1]-p[:,1]*q[:,0]
    with np.errstate(divide='ignore',invalid='ignore'):
        f=cross(d,v)/cross(u,v);g=cross(u,d)/cross(u,v)
    ix=(f>=0)&(g>=0)&(f+g<=1)
    return np.max(a[ix,2]+u[ix,2]*f[ix]+v[ix,2]*g[ix],initial=-10.)
for a,b in [((98.25,3.38),(98.25,-6.32)),((98.25,-6.32),(101.41,-6.32)),((98.25,-2.),(101.41,-2.)),((101.41,-6.32),(101.41,-2.))]:
    for x,y in np.linspace(a,b,72):
        support=[floor(x+i,y+j)for i,j in [(-.09,-.07),(.09,.07),(0.,0.)]]
        assert .302<=max(support)<=.334,(x,y,support)
print('Bound garden meshes:',{k:len(v)for k,v in shapes.items()})
print('All fixed surfaces face their normals. Dry and low-water routes clear, with real sole support.')