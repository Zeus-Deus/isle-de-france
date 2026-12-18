"""Authoring and placement contract for a walking surface continuous with West Shore.
Use source topology, not a resampled preview of the same elevation function.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());meshes=[u for u in m['meshes'] if u['name'].startswith('SM_SpurBed')]
assert meshes,'no route extending the sand contact mesh'
route=json.loads((p/'trail.json').read_text());centres=np.array(route['line']);xy=centres[:,:2];z=centres[:,2];step=np.linalg.norm(np.diff(xy,axis=0),axis=-1)
assert np.isfinite(centres).all() and len(xy)>1000 and step.min()>.025 and step.max()<.42
assert np.linalg.norm(xy[0]-[-4.55,6.37])<.3 and z[0]<1.1 and z[-1]>225 and step.sum()>860
assert all(b>a for a,b in zip(route['rest'],route['rest'][1:]))
held=np.zeros(len(step),bool)
for i,j in route['scrambles']:
    assert 0<i<j<len(xy) and z[j]-z[i]>1.45
    assert np.std(np.diff(xy[i:j],axis=0)/step[i:j-1,None],axis=0).max()<.03
    held[i:j]=True
assert held.sum()>28
for i in route['rest']:assert np.ptp(z[i-3:i+4])<.22
assert max(abs(np.diff(z)[~held]/step[~held]))<.66,('grade',np.max(abs(np.diff(z)[~held]/step[~held])))
assert max(abs(np.diff(z)[held]/step[held]))<3.7
assert abs(z[-1]-z[-6])<.1
# Walk both shoe lanes through the actual triangles in plan view. Check joins
# from the ridge outward; no gap may be hidden by the simpler plateau below.
D=np.gradient(xy,axis=0);D/=np.linalg.norm(D,axis=1)[:,None];R=np.c_[-D[:,1],D[:,0]]
pts=(xy[None,:,:]+np.asarray([0,-.32,.32])[:,None,None]*R).reshape(-1,2)
measured=np.full(len(pts),-1.e6)
for u in meshes:
    assert u['collision'] and u['mat']=='M_SpurBed'
    v,t=load(p/u['file']);q=v[:,:3].astype(float);assert np.isfinite(v).all()
    assert q.shape[0]<550000
    mask=np.flatnonzero(np.all((q[:,:2].min(0)<=pts)&(pts<=q[:,:2].max(0)),1))
    if len(mask)==0:continue
    tri=q[t];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);assert np.min(norm[:,2])>0
    tree=cKDTree(tri[:,:,:2].mean(1));ids=tree.query(pts[mask],k=20)[1]
    a,b,c=np.moveaxis(tri[ids],2,0);b=b-a;c=c-a;diff=pts[mask,None,:]-a[:,:,:2]
    def det(x,y):return x[:,:,0]*y[:,:,1]-x[:,:,1]*y[:,:,0]
    denom=det(b,c);u0=det(diff,c)/denom;u1=det(b,diff)/denom
    hit=(u0>=-.0004)&(u1>=-.0004)&(u0+u1<=1.0004)
    heights=np.where(hit,a[:,:,2]+b[:,:,2]*u0+c[:,:,2]*u1,-1.e6)
    measured[mask]=np.maximum(measured[mask],np.max(heights,axis=1))
measured=measured.reshape(3,-1);admit=xy[:,1]>20.4
for M in measured:
    ids=np.flatnonzero((M<-2)&admit);assert not len(ids),('no surface',ids[:12],xy[ids[:3]])
    residual=np.abs(M-z);idx=np.argmax(np.where(admit,residual,-1))
    assert residual[idx]<.162,('unseated',idx,centres[idx],M[idx],residual[idx])
    diff=abs(np.diff(M));assert diff[admit[1:]&~held].max()<.219
print('3 lanes across',len(meshes),'beds,',len(centres),'sections; length, rise m, steep scrambles',round(float(step.sum()),2),round(z[-1]-z[0],2),len(route['scrambles']))
