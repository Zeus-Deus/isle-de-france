"""The inside of the receiving jar cannot protrude through the glaze.
Test the exported sections rather than normals, which may agree perfectly
with a self-intersecting solid. All dimensions in the tide court frame.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

folder=Path(sys.argv[1])

def section(name):
    p,t=load(folder/('SM_'+name+'.bin'))
    tri=p[t,:3].astype(float)-[105.978,-4.718,0.]
    r=np.linalg.norm(tri[:,:,:2],axis=2)
    return tri[(r.max(1)<.27)&(tri[:,:,2].min(1)>.57)]


def bore(f,z,theta):
    # Ray along a radial spoke through a horizontal slice of the real mesh.
    direction=np.array([np.cos(theta),np.sin(theta),0.])
    a,b,c=f.transpose(1,0,2);u,v=b-a,c-a;norm=np.cross(u,v)
    det=norm@direction
    with np.errstate(divide='ignore',invalid='ignore'):
        d=(np.einsum('ij,ij->i',a,norm)-z*norm[:,2])/det
        q=d[:,None]*direction+[0.,0.,z]-a
        i=np.cross(q,v)@direction/det;j=np.cross(u,q)@direction/det
        m=(i>=0)&(j>=0)&(i+j<=1)&(d>0)&(abs(det)>1.e-10)
    ids=np.flatnonzero(m);ids=ids[np.argsort(d[ids])]
    assert len(ids)==2,(z,theta,d[ids])
    inner,outer=ids
    assert det[inner]<0<det[outer],('inside-out turned wall',z,d[ids])
    return d[inner],d[outer]

vessel=section('Headworks');load_bowl=section('Charge')
thick=[];gap=[];minimum=load_bowl[:,:,2].min()-.212
assert minimum>.657 and load_bowl[:,:,2].max()-minimum>.36
for angle in np.linspace(.037,2*np.pi+.037,17,endpoint=False):
    for z in np.linspace(.6759,1.0524,41):
        a,b=bore(vessel,z,angle);thick.append(b-a)
        gap.append(a-np.linalg.norm(load_bowl[:,:,:2],axis=-1).max())
assert min(thick)>.009 and min(gap)>.019,(min(thick),min(gap))
print('Load clear throughout a 212 mm drop. Wall, least radial gap (mm):',np.round(np.array([min(thick),min(gap)])*1000,2))
