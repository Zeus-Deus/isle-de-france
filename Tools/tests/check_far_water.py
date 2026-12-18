"""Check the fictitious swash line and fog edge from the same two angles.
At the far end of the water mesh, no strip of Caribbean blue in deep water.
"""
from pathlib import Path
import sys,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);measures=[]
for key in ('brow','east'):
 q=p.parent/(p.name+'-'+key);r=next(csv.DictReader((q/'route.csv').open()));e=np.array([float(r['eye'+k])for k in 'xyz'])*.01
 img=np.asarray(Image.open(q/'view_00000.png').convert('RGB')).astype(float);assert img.shape==(810,1440,3)
 if key=='brow':
  # The first ten rows of sea should dissolve visibly into the air.
  col=np.median(img[226:295,145:410],axis=1);x=col.mean(-1);top=int(np.argmin(np.diff(x)))
  contrast=x[:9].mean()-x[16:21].mean();slope=x[16:22].mean()-x[-13:].mean();print('Sky edge and range gradient',round(contrast,2),round(slope,2));measures.extend([contrast<54.,slope>8.])
 else:
  # Look over the extension at three distances beyond the chart boundaries.
  u,v=np.deg2rad([float(r['yaw']),float(r['pitch'])]);c,s,g,b=np.cos(u),np.sin(u),np.cos(v),np.sin(v);view=np.array([[g*c,g*s,b],[-s,c,0],[-b*c,-b*s,g]])
  world=np.array([[x,y,0.]for x in np.linspace(2120.,2990.,83)for y in np.linspace(-235.,257.,115)])
  z=(world-e)@view.T;uv=np.rint(z[:,1:]/z[:,:1]*[1,-1]*720/np.tan(np.deg2rad(44))+[720,405]).astype(int);uv=np.unique(uv[(uv[:,0]<1440)&(uv[:,1]>250)],axis=0)
  color=img[uv[:,1],uv[:,0]];margin=np.percentile(color[:,1]-color[:,0],[10,50,96]);print('Out-of-chart G-R',np.round(margin,2),len(color));measures.append(np.ptp(margin)<27)
assert all(measures),measures
