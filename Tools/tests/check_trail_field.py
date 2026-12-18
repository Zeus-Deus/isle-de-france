"""Read the exact binary that the hiking controller consumes, not the source plan."""
from pathlib import Path
import sys,struct,math
import numpy as np
from scipy.spatial import cKDTree
p=Path(sys.argv[1])/'Spur.trail';data=p.read_bytes();ptr=0

def get(fmt):
    global ptr
    row=struct.unpack_from('<'+fmt,data,ptr);ptr+=struct.calcsize('<'+fmt);return row

def vectors(n,k):
    global ptr
    a=np.frombuffer(data,dtype='<f4',count=n*k,offset=ptr).reshape(n,k);ptr+=a.nbytes
    assert np.isfinite(a).all();return a

tag,n,c,f,s,r=get('6I');assert tag==0x32524d4c and 1300<n<18000 and c==3
q=vectors(n,3)*.01;pitch=np.array([get('ii')for i in range(c)]);assert np.all(np.diff(pitch.flatten())>0)
assert {get('48s')[0].rstrip(b'\0').decode() for i in range(f)}=={f'SM_SpurBed{i:02d}'for i in range(9)}
tree=cKDTree(q[:,:2]);catalog={};poses=0
for j in range(s):
    name=get('48s')[0].rstrip(b'\0').decode();num,cull,shadows,trace,collide=get('iiiii');assert 0<num<=100000 and cull>=1000
    items=vectors(num,9);assert np.min(items[:,6:])>.001 and np.abs(items[:,:3]).max()<200000.
    catalog.setdefault(name,[]).append(items);poses+=num
trunks=vectors(r,3)/100.;assert ptr==len(data)
assert 'SM_FieldGate' in catalog and 'SM_TrailTie' in catalog and 'SM_TrailFork' in catalog,'no wayfinding'
assert np.linalg.norm(catalog['SM_FieldGate'][0][0,:3]*.01-[.01,24.,1.24])<.13
assert len(trunks)>65 and min(tree.query(trunks[:,:2])[0]-trunks[:,2])>.41
for i in range(6):
    wood=np.vstack(catalog['SM_Copse%dWood'%i]);leaves=np.vstack(catalog['SM_Copse%dLeaf'%i]);assert len(wood)>=3 and np.array_equal(wood,leaves)
    u,i0=tree.query(wood[:,:2]*.01);assert np.all(u>1.82*wood[:,6]),'low stem occupies centre'
    assert np.all(q[i0,1]>15.)
markers=np.vstack(catalog['SM_TrailTie']+catalog['SM_TrailFork']);d,idx=tree.query(markers[:,:2]*.01)
assert min(d)>.82 and max(d)<2.21 and len(markers)>28
run=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q[:,:2],axis=0),axis=-1))];gaps=np.diff(np.sort(np.r_[0,run[idx],run[-1]]));assert np.max(gaps)<53.
print('Gate,',len(markers),'tied leads; longest gap m',round(gaps.max(),1),'instances',poses,'obstacles',len(trunks),'sha inputs, bytes',len(data))
