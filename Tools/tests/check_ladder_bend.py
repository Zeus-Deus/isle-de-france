"""Swept leg volumes through the fixed rungs. Do not equate shoe-sole clearance with knee room."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
coast=Path(sys.argv[1]);q=np.array([list(map(float,r.split()[1:]))for r in Path(sys.argv[2]).read_text().splitlines()if r.startswith('p ')])
assert q.shape[0]>=1000 and q.shape[1]>=12
norm=lambda a:np.linalg.norm(a,axis=-1,keepdims=True)
unit=lambda a:a/np.maximum(norm(a),1.e-9)
steps=q[:,0];error=[]
for j,side in enumerate((-1,1)):
 x=np.full(len(q),-52.-10.1*side)
 foot=np.stack([x,q[:,7+2*j],q[:,8+2*j]],1);hip=np.stack([x,q[:,3],q[:,4]],1)
 ankle=foot+[0,0,10.];axis=unit(hip-ankle);length=norm(hip-ankle)
 along=(39**2-44**2+length**2)/(2*length)
 pole=np.stack([-side*q[:,12],q[:,13],np.zeros(len(q))],1) if q.shape[1]>=14 else np.array([-.08*side,1.,0.])
 knee=ankle+along*axis+unit(pole-axis*np.sum(axis*pole,1,keepdims=True))*np.sqrt(np.maximum(0.,39**2-along**2))
 for name,start,end,offset in [('Shin',ankle,knee,49),('Thigh',knee,hip,93)]:
  v,_=load(coast/('SM_'+name+'Stride'+('Left' if not j else '')+'.bin'));p=v[:,:3]*100
  z=unit(end-start);a=unit(np.cross([-1.,0.,0.],z));b=np.cross(z,a)
  orient=np.stack([a,b,z],-1);bad=[];worst=0.;peak=0;worstpt=None
  for i in np.flatnonzero((steps<7.2)&(steps>=.01)):
   # Measured nonuniform tread extent, excluding its .3 cm surface tolerance.
   pts=(p-[0.,0.,offset])@orient[i].T+end[i]
   x,y,h=pts.T
   sz=1.5-np.abs((h+55.)%24.-12.);sz=np.minimum(sz,54.8-h)
   stepsd=np.minimum.reduce([22.4-np.abs(x+52.),4.06-np.abs(y+119.4),sz])
   post=np.minimum(1.48-np.hypot(abs(x+52.)-27.2,y+119.4),69.7-h)
   pad=np.minimum.reduce([21.-np.abs(x+52.),5.98-np.abs(y+91.2),.86-np.abs(h-65.4)])
   dist=np.maximum.reduce([stepsd,post,pad]);idx=dist.argmax();top=dist[idx]
   if top>0:
    bad.append(round(steps[i],3));
    if top>worst:worst=float(top);peak=i;worstpt=pts[idx].round(2)
  print('leg',j,name,'unsafe',len(bad),'range',bad[:1],bad[-1:],'max intrusion',round(worst,2),'at',round(steps[peak],3),worstpt,flush=True)
  if bad:error.append((j,name,len(bad)))
assert not error,error
