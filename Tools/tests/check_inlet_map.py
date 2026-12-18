"""Prove what the swimmers hit against the installed placements and original faces.
The original slip chart samples three *beds*, not the offshore ledge instancers.
"""
from pathlib import Path
import sys,struct,json
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import map_coordinates
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
p,art=map(Path,sys.argv[1:]);assert p.exists(),'missing the close rock chart'
raw=p.read_bytes();tag,nx,ny,dx,x0,y0,scale,n=struct.unpack_from('<4sIIffffI',raw)
assert tag==b'ROC1' and n==nx*ny and len(raw)==32+n*4 and dx<=.126 and scale<.0021
rocks=np.frombuffer(raw,'<i2',offset=32).reshape(ny,nx,2).astype(float)*scale
near=rocks[:,:,0];guard=rocks[:,:,1];assert np.isfinite(near).all() and (guard>=near-.001).all()
record=json.loads((art/'placement.json').read_text());count=0;checked=0;error=[];areas=[]
rng=np.random.default_rng(2831)
for stand in record['stands']:
 name=stand['mesh']
 if not name.startswith(('SM_Ledge','SM_Reef','SM_Basalt')):continue
 v,t=load(art/(name+'.bin'));pts=v[:,:3].astype(float)
 for x,y,z,yaw,pitch,roll,sx,sy,sz in stand['poses']:
    trans=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True)
    q=trans.apply(pts*[sx,sy,sz])+np.array([x,y,z])*.01
    if q[:,1].min()>-3.4:continue
    count+=1
    p=q[t[rng.integers(0,len(t),7000)]];s=rng.dirichlet([1.,1.,1.],size=len(p));sample=(p*s[:,:,None]).sum(1)
    sample=np.vstack((sample,q[::5]));sample=sample[(sample[:,1]<-3.4)&(sample[:,2]>-3.)]
    if not len(sample):continue
    x,y,z=sample.T;pos=[(y-y0)/dx,(x-x0)/dx];cap=map_coordinates(near,pos,order=1,mode='constant',cval=-8.)
    error.append(np.max(z-cap));checked+=len(z)
    theta=rng.uniform(-np.pi,np.pi,len(z));r=rng.uniform(.06,1.66,len(z));pos=[(y+r*np.sin(theta)-y0)/dx,(x+r*np.cos(theta)-x0)/dx];halo=map_coordinates(guard,pos,order=1,mode='constant',cval=-8.)
    areas.append(np.max(z-halo))
print('unwelded terrain, faces and vertices sampled',count,checked,'peak above point / fin envelope, m',max(error),max(areas))
assert count>=40 and checked>300000 and max(error)<.028 and max(areas)<.019
