"""Landing and wing clearance against the actual encoded landscape, not a flat model."""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from grove import Field
from assets import load
bed,flight,forest,coast,route=map(Path,sys.argv[1:]);field=Field(bed)
q=np.genfromtxt(route,delimiter=',',names=True);t,x,y,z,yaw,roll=(q[k]for k in ('time','x','y','z','yaw','roll'))
assert t[-1]>145. and np.max(np.diff(t))<.08
p=np.c_[x,y,z];flat=p[:,:2];h=field.surface(flat[t<12])[0];gap=z[:len(h)]-h
print('foot gap after release at 0.1s, 1s, 3s',np.round(np.interp([.1,1,3],t[:len(h)],gap),2));assert gap[0]>-.05 and gap[t[:len(h)]>=.17].min()>.30
centres=[]
for m in ('SM_BrabantSouth','SM_BrabantNorth'):
 v,_=load(coast/(m+'.bin'));centres.append(v[:,:3])
v=np.vstack(centres);I=np.where(y>305)[0][::4];k=cKDTree(v[:,:2]);delta,ind=k.query(flat[I],k=20);ok=delta<15
margins=np.where(ok,z[I,None]-v[ind,2],np.inf)
print('min clearance from DEM samples within 15 m',np.round(np.min(margins),2));assert np.min(margins)>7
# Bounding tubes under wing tips and under pilot, against real collision stands.
k=flat[(z<22.)&(y<6.)];assert len(k)
path=cKDTree(k);q=json.loads((coast/'placement.json').read_text());nearest={}
foil,_=load(flight/'SM_SailWing.bin');j=np.where((z<21.)&(y<6.))[0]
from scipy.spatial.transform import Rotation
cells=np.unique(np.rint(foil[:,:3]*20).astype(int),axis=0)*.05
# Last flared canopy overhead before releasing tension. The pilot can look
# about, but yaw of the assembly remains independent of the head.
sample=j[::max(1,int(round(.07/np.median(np.diff(t)))))]
sample=np.unique(np.r_[sample,j[-1]])
R=Rotation.from_euler('ZYX',np.c_[yaw[sample],np.zeros(len(sample)),-roll[sample]]).as_matrix()
# A coarse voxel lookup gives a conservative lower bound. Only evaluate
# fine pair distances inside the collision band; pruning must never miss
# the original failing contacts in the fronds and filao crowns.
swept=(p[sample,None,:]+[0.,0.,1.54]+cells@R.transpose(0,2,1)).reshape(-1,3)
hull=cKDTree(swept)
from scipy.ndimage import distance_transform_edt
lo=swept.min(0)-2.;hi=swept.max(0)+2.;scale=4.
field=np.ones(np.ceil((hi-lo)*scale+1.).astype(int),bool)
index=lambda v:tuple(np.rint((v-lo)*scale).astype(int).T)
field[index(swept)]=False;metres=distance_transform_edt(field)/scale
def candidates(v):
    a=v[((v>=lo)&(v<=hi)).all(axis=1)]
    return a[metres[index(a)]<1.6+np.sqrt(3)/scale]
body=cKDTree(p[j]+[0.,0.,.77])
for patch in q['stands']:
 if not patch.get('collision') and not patch['mesh'].startswith(('SM_Filao','SM_Fronds')):continue
 a=np.asarray(patch['poses']);d,i=path.query(a[:,:2]*.01);close=a[d<17.]
 if not len(close):continue
 verts,_=load(coast/(patch['mesh']+'.bin'))
 for P in close:
    pitch,heading,tilt=P[4],P[3],P[5];R=Rotation.from_euler('ZYX',[heading,-pitch,-tilt],degrees=True).as_matrix()
    v=verts[:,:3]*P[6:]@R.T+P[:3]*.01
    breach=body.query(v)[0].min()
    wing=min(1.6,hull.query(candidates(v),distance_upper_bound=1.6)[0].min(initial=1.6))
    label=patch['mesh'];nearest[label]=np.minimum(nearest.get(label,[100,100]),[breach,wing]);
for m,val in nearest.items():print(m,'body / canopy m (clipped at 1.6)',val.round(2))
assert min(row[0]for row in nearest.values())>.87 and min(row[1]for row in nearest.values())>1.3
