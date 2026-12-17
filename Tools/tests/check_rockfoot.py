"""Evaluate open scan edges against the actual, nonplanar sand under each
instance. Single-sided slivers must not describe a shelf hanging in the air.
Check the ordinary visible rim, not wetting or a bounding box centre."""
from pathlib import Path
import sys, json, numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());g=Ground(p)
from collections import defaultdict
a=defaultdict(list)
for v in plan['stands']:
 if v['mesh'].startswith(('SM_Basalt','SM_Reef','SM_Ledge')):a[v['mesh']]+=v['poses']
issues=[];reach=[];total=0
for k,rows in a.items():
 file=p/(k+'.bin');_,n,t,_=map(int,np.fromfile(file,'<u4',4));v=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18))[:,:3]
 idx=np.memmap(file,'<u4',mode='r',offset=16+72*n,shape=(t,3));pos,ids=np.unique(np.round(v,5),axis=0,return_inverse=True);e=ids[idx];e1=np.roll(e,1,1);pairs=np.minimum(e,e1)*len(pos)+np.maximum(e,e1);x,c=np.unique(pairs.ravel(),return_counts=True);rim=pos[np.unique(x[c==1]//len(pos))];print(k,'original source boundary samples',len(rim))
 for row in rows:
  x,y,z,yaw,pitch,roll,sx,sy,sz=row
  if abs(x)>8200 or y< -6600:continue
  total+=1
  if not len(rim):continue
  pts=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(rim*[sx,sy,sz])+np.array([x,y,z])*.01
  h=pts[:,2]-g.height(pts[:,0],pts[:,1]);height=pts[:,2];exposed=(h>.02)&(height>-.10)
  if np.any(exposed):issues.append((k,int(x),int(y),int(exposed.sum()),round(float(h[exposed].max()),3)))
  reach.append(float(np.max(h)))
print('tested',total,'ledges; open edges above the bed at',len(issues),'sites',issues[:12]);assert total>=22 and not issues,'visible cut edge on open scan'
