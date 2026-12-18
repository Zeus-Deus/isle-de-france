"""CPU projection for independent camera-clearance checks. This is diagnostic only.
Record min view ray clearance from the sleeves and waist proxy at the lowest tilt.
"""
from pathlib import Path
import sys,numpy as np,csv
p=Path(sys.argv[1]);rows=list(csv.DictReader((p/'route.csv').open()));grips=list(csv.DictReader((p/'scramble.csv').open()));shapes=[]
for r,w in zip(rows,grips):
 if int(w['weight'])!=1:continue
 e=np.array([float(r['eye'+k]) for k in 'xyz']);g=np.array([[float(w[h+k])for k in 'xyz']for h in ('left','right')]);yaw,pitch=np.deg2rad([float(r[s])for s in ('yaw','pitch')]);c,s=np.cos(yaw),np.sin(yaw);a,b=np.cos(pitch),np.sin(pitch);view=np.array([[a*c,a*s,b],[-s,c,0],[-b*c,-b*s,a]]);d=g-e;local=d@view.T;screen=local[:,1:]/np.maximum(.001,local[:,:1]);fac=.5/np.tan(np.deg2rad(44));uv=screen*fac*[1.,-16./9.]+.5;show=((uv[:,0]>.05)&(uv[:,0]<.95)&(uv[:,1]>.05)&(uv[:,1]<.95))
 shapes.append([float(r['frame']),float(r['pitch']),*np.linalg.norm(d,axis=1),*show.astype(float)])
x=np.array(shapes);u=x[(x[:,1]>-15)&(x[:,1]<25)];print(len(u),'neutral view · one wrist/ two/ nearest/ median distance',np.mean(u[:,4:].sum(1)>0).round(2),np.mean(u[:,4:].sum(1)>1).round(2),x[:,2:4].min().round(1),np.median(x[:,2:4]).round(1))
assert np.mean(u[:,4:].sum(1)>0)>.69 and np.median(x[:,2:4])>30
