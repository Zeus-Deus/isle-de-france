"""Project the real plate into the moving player lens. Its three bores must read above the crop."""
from pathlib import Path
import sys,json,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'launch.csv').open()));n=len(q)
assert n==m['frames'] and 'index_x' in q[0], 'no recorded physical disc position'
col=lambda k:np.array([float(i[k])for i in q]);vec=lambda k:np.stack([col(k+'_'+axis)for axis in 'xyz'],1)
d=vec('index');normal=vec('dial_n');hold=col('reading')>=2.959;frame=np.where(hold)[0]
assert len(frame)>=1.25*m['rate'] and np.min(col('fitted')[hold])==1 and col('grip')[hold].min()>=1
assert np.max(col('grip_error')[hold])<.045 and np.all(col('fitted')[col('reading')<2.15]==0)
# Project an entire bounding sphere. Leave room for inspection with Q.
f=m['w']*.5/np.tan(np.deg2rad(.5*col('lens')[hold]));x,y,z=d[hold].T
u=m['w']*.5+f*y/x;v=m['h']*.5-f*z/x;cosine=np.sum(-d[hold]*normal[hold],axis=1)/np.linalg.norm(d[hold],axis=1)
r=f*9.04/np.sqrt(x*x-9.04**2)*(1.+.5*(y*y+z*z)/(x-9.04)**2)
edge=np.minimum.reduce([u,m['w']-u,v,m['h']-v])-r
print('Inspection frames',len(frame),'range',frame[0],frame[-1],'centre',np.round([u.min(),u.max(),v.min(),v.max()]),'diameter min/max',np.round([2*r.min(),2*r.max()]),'nearest margin',edge.min(),'incidence',cosine.min())
assert min(edge)>12 and min(r)>.077*m['w'] and min(cosine)>.89
assert not col('fitted')[-1] and np.max(col('reading'))>=2.96
for idx in np.linspace(0,len(frame)-1,7).round().astype(int):
 c=Image.open(p/('view_%05d.png'%frame[idx])).convert('RGB');px=np.asarray(c,dtype='i2');Y,X=np.ogrid[:m['h'],:m['w']];spot=((X-u[idx])**2+(Y-v[idx])**2)<(.81*r[idx])**2
 C=px[spot];assert np.std(C.mean(1))>13 and np.max(C.mean(1))>88,'lost enamel or silhouette'
print('Plate fully presented at the normal eye.')
