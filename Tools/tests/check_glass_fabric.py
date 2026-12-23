"""Glass Row: check the shipped walking limits against indexed art, in metres.

check_glass_fabric.py ART ROUTE: ROUTE is stdout of check_glass_path.cc
against the four field files. The upper landing must already be in ART.
"""
from pathlib import Path
import sys,json
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load

art=Path(sys.argv[1]);route=Path(sys.argv[2]).read_text().splitlines()
areas=[list(map(float,x.split()[1:])) for x in route if x.startswith('area ')]
assert len(areas)==20 and route[-1]=='180 origins, 3780 paths through shared doors', 'not the complete walking contract'
lib=json.loads((art/'manifest.json').read_text())
meshes={v['name']:v for v in lib['meshes']};materials={m['name']:m for m in lib['materials']}
assert len(meshes)==len(lib['meshes'])
parts=['SM_Row'+part+str(i) for i in range(1,5) for part in ('Flags','North','South','Soffit')]
assert set(parts)<=set(meshes), 'no street at the head of the service stair'
assert 'M_RowStone' in materials
surface,=materials['M_RowStone']['blocks']
assert surface['outputs']==['Albedo','Nrm','Rough','Spec','Cavity'] and 'soaked' not in surface['code']
assert surface['inputs']['Family']=='Alpha' and surface['inputs']['LavaN']=='T_DoleriteN'
# T_Basalt is a scan atlas. Repeated over a wall its padding shows as shards.
assert 'T_Basalt' not in surface['inputs'].values(), 'an unwrapped scan is tiled over the street'


def fabric(name):
    m=meshes[name]
    assert m['mat']==('M_Spillway' if name=='SM_GlassTurn' else 'M_RowStone')
    assert not m['collision'] and not m['nanite'] and m['file']==name+'.bin'
    v,t=load(art/m['file']);assert np.isfinite(v).all() and len(np.unique(t))==len(v) and t.max()<len(v)
    q=v[t,:3].astype(float);norm=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    assert (np.einsum('ijk,ik->ij',v[t,3:6],norm)>0.).all(),name
    assert abs(np.linalg.norm(v[:,3:6],axis=1)-1.).max()<.00001
    if name!='SM_GlassTurn':
        assert 60<len(q)<92000 and np.ptp(v[:,0])<27.5,(name,len(q))
        assert v[:,0].min()>=22.749 and v[:,0].max()<=102.121 and v[:,2].min()>=-.021
        # No ceiling or bed is allowed to break out of a surveyed envelope.
        inside=np.zeros(len(v),bool)
        for x,X,y,Y,h in [(22.75,102.12,-13.1,-10.6,3.38),(26.7,57.6,-15.65,-9.32,3.29),
                            (73.45,83.75,-16.36,-13.1,3.64),(95.96,99.94,-16.46,-13.1,3.45)]:
            inside|=((v[:,0]>=x-.001)&(v[:,0]<=X+.001)&(v[:,1]>=y-.001)&(v[:,1]<=Y+.001)&(v[:,2]<=h+.001))
        assert inside.all(),(name,v[~inside,:3][:3])
        assert not ((v[:,0]>100.09)&(v[:,1]<-13.10001)).any(), 'overlap at the old sill'
    return q


def hits(q,low,high):
    # Reject only on a separating axis: a lintel crossing this doorway can
    # have all three corners well outside the traveller's swept volume.
    low=np.asarray(low);high=np.asarray(high)
    near=(q.max(1)>low).all(1)&(q.min(1)<high).all(1)
    v=q[near]-(low+high)*.5
    e=v-np.roll(v,1,axis=1)
    axes=np.concatenate((np.cross(e[:,0],e[:,1])[:,None],np.cross(e[:,:,None],np.eye(3)).reshape(len(e),9,3)),axis=1)
    proj=axes@v.transpose(0,2,1);ext=abs(axes)@((high-low)*.5)+1.e-10
    return np.flatnonzero(near)[((proj.min(2)<=ext)&(proj.max(2)>=-ext)).all(1)]


def check_strip(key,q):
    # The first four areas are checked by check_glass_turn.py. Include the
    # entire fifth (seam), not just an axial ray from its centre.
    for i,(x,X,y,Y) in enumerate(areas[4:],4):
        bad=hits(q,[x-.42,y-.42,.355],[X+.42,Y+.42,2.52])
        assert not len(bad),(key,i,len(bad),q[bad[0]])


def plane(f,points):
    # Lower and upper encounters of vertical rays fired from the player eye.
    low=np.full(len(points),-np.inf);high=np.full(len(points),np.inf)
    for tri in f:
        a,b,c=tri;u=b-a;v=c-a;det=u[0]*v[1]-u[1]*v[0]
        if abs(det)<1.e-12:continue
        start=np.searchsorted(points[:,0],min(a[0],b[0],c[0])-1.e-6)
        end=np.searchsorted(points[:,0],max(a[0],b[0],c[0])+1.e-6)
        if start>=end:continue
        d=points[start:end]-a[:2]
        s=(d[:,0]*v[1]-d[:,1]*v[0])/det;t=(d[:,1]*u[0]-d[:,0]*u[1])/det
        mask=(s>=-1.e-6)&(t>=-1.e-6)&(s+t<=1.000001)
        z=a[2]+s*u[2]+t*v[2]
        low[start:end]=np.maximum(low[start:end],np.where(mask&(z<1.94),z,-np.inf))
        high[start:end]=np.minimum(high[start:end],np.where(mask&(z>1.94),z,np.inf))
    return low,high


flags=[];soffit=[];count=0
for key in parts+['SM_GlassTurn']:
    q=fabric(key);check_strip(key,q);count+=len(q)
    if 'Flags'in key or 'GlassTurn'in key:flags.append(q[q[:,:,2].max(1)>.28])
    if 'Soffit'in key or 'GlassTurn'in key:soffit.append(q[q[:,:,2].min(1)>2.5])
    if 'Flags'in key:assert q[:,:,2].max()<.325
    if 'Soffit'in key:assert q[:,:,2].min()>2.52
    assert not len(hits(q,[23.60,-11.90,1.88],[101.16,-11.80,2.0])), 'broken long sight'
points=[]
for x,X,y,Y in areas[4:]:
    for a in np.linspace(x,X,2+round((X-x)/.145)):
        for b in np.linspace(y,Y,2+round((Y-y)/.28)):points.append([a,b])
points.extend([[a,b]for a in (100.90,101.16,101.35) for b in (-13.1001,-13.1,-13.0999)])
points=np.unique(points,axis=0);points=points[points[:,0].argsort()]
sole,_=plane(np.concatenate(flags),points);_,top=plane(np.concatenate(soffit),points)
for value,a,b in ((sole,.296,.325),(top,2.52,3.65)):
    out=(value<a)|(value>b);assert not out.any(),(out.sum(),points[out][:6],value[out][:6])
print('Glass Row:',len(parts),'sections,',count,'triangles with stair,',len(points),'supports and ceilings',
      'sole',round(sole.min(),4),round(sole.max(),4),'head',round(top.min(),4),round(top.max(),4))
