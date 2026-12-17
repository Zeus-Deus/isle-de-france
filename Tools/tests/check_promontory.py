"""Probe exposed parts of the scans at sand height with the authored poses,
not nominal object scales alone. Avoid an embankment across the northern walk.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast,sand
p=Path(sys.argv[1]);m=json.loads((p/'placement.json').read_text());upper=[];low=[]
for s in m['stands']:
 k=s['mesh']
 if not k.startswith(('SM_Basalt','SM_Reef','SM_Ledge')):continue
 file=p/(k+'.bin');_,n,_,_=np.fromfile(file,'<u4',4);v=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18))[::9,:3]
 for r in s['poses']:
  x,y,z,yaw,pit,roll,sx,sy,sz=r
  if x<1500 or x>13600 or y< -6300 or y>4400:continue
  q=Rotation.from_euler('ZYX',[yaw,-pit,-roll],degrees=True).apply(v*[sx,sy,sz])+np.array([x,y,z])*.01
  h=q[:,2]-sand(q[:,0],q[:,1]);a=q[:,1]-coast(q[:,0]);mask=(q[:,2]>-.035)&(h>.04)&(a<6.4)&(a>-5.)
  if np.any(mask):upper.extend(q[:,0][mask&(h>.52)]);low.extend(q[:,0][mask]);
d=np.arange(29.,95.,.5);z=np.histogram(upper,d)[0]>0;t=np.histogram(low,d)[0]>0
from scipy.ndimage import label
clusters,n=label(z);values=np.bincount(clusters)[1:]*.5
print('North: visible rocky fraction, over-knee fraction and longest tall outcrop, m',t.mean(),z.mean(),np.max(values,initial=0));assert .14<t.mean()<.68 and z.mean()<.29 and np.max(values,initial=0)<8.7,'continuous high northern ledges'
