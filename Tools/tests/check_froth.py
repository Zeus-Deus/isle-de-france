"""Whitewater breakup, measured at a preselected shore patch, off the glint.
Count resolved foam islands, not isolated single-pixel sparkles. Keep broad
energy and water texture so clipping/brightening the whole picture can't pass.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv

def measure(p):
 m=json.loads((p/'take.json').read_text());assert m['route']=='wash' and (m['w'],m['h'],m['frames'],m['rate'])==(1344,756,171,30)
 vals=[];seq=[]
 for i in range(0,m['frames'],3):
  x=cv2.imread(str(p/f'view_{i:05d}.png'))[162:640,760:1240].astype('f')
  b,g,r=x.transpose(2,0,1);y=.21*r+.715*g+.075*b;w=(x.min(2)>181)&(np.ptp(x,axis=2)<32)
  v=cv2.morphologyEx(w.astype('u1'),cv2.MORPH_OPEN,np.ones((2,2),'u1'));s=cv2.connectedComponentsWithStats(v,8)[2][1:];z=s[:,4]
  chip=(z>=3)&(z<124);n=chip.sum();vals.append([w.mean(),n,z[chip].sum()/max(1,z.sum()),(abs(y-cv2.GaussianBlur(y,(0,0),2))>18).mean(),max(z,default=0)])
  seq.append(cv2.resize(y,(96,95),interpolation=cv2.INTER_AREA))
 print(p.name,'light fraction, small islets, share, crisp texture, largest patch', np.percentile(vals,[10,50,90],axis=0).round(5));return np.median(vals,axis=0),np.abs(np.diff(seq,axis=0)).mean()
p,q=map(Path,sys.argv[1:]);a,u=measure(p);b,v=measure(q)
poses=[list(csv.DictReader((f/'route.csv').open())) for f in (p,q)];assert len(poses[0])==len(poses[1])==171
assert all(i[k]==j[k] for i,j in zip(*poses) for k in ('yaw','pitch','roll','world','sun','eyex','eyey','eyez'))
assert b[1]>1.14*a[1] and b[2]>a[2]*1.09,'still a ribbon rather than small islands'
assert b[3]>.95*a[3] and .75*a[0]<b[0]<1.6*a[0] and b[4]<a[4]*1.28,'white slab or over-suppressed foam'
assert .83*u<v<1.6*u,'implausible breakup speed'
