"""Probe actual boulder-adjacent sand samples in the flickering part of the frame.
Compare the former dark rim, a bare control and the narrower shoulder. Keep
irregular contact; do not paint another uniform shadow band up the flank.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
u,v,w=map(Path,sys.argv[1:]);m,n,k=[json.loads((x/'take.json').read_text())for x in (u,v,w)]
assert m['w']==n['w']==k['w']==1344 and m['frames']==n['frames']==k['frames']==151 and m['route']==n['route']==k['route']=='basalt'
rows=[list(csv.DictReader((d/'route.csv').open())) for d in(u,v,w)]
assert all(a[t]==b[t]==c[t] for a,b,c in zip(*rows) for t in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
r=[]
for j in range(0,m['frames'],5):
 rgb=[cv2.imread(str(path/f'view_{j:05d}.png'))[316:635,210:1057].astype('f') for path in(u,v,w)]
 dark=((rgb[0].mean(2)<88.)&(np.ptp(rgb[0],axis=2)<53)).astype('u1');dark=cv2.morphologyEx(dark,cv2.MORPH_OPEN,np.ones((9,9),'u1'))
 d=cv2.distanceTransform(1-dark,cv2.DIST_L2,5)
 a,b,c=[q@np.float32([.072,.715,.213]) for q in rgb]
 sand=(rgb[0][:,:,2]>rgb[0][:,:,0]+4)&(a>93.)
 neck=(d>5.)&(d<21.)&sand
 vals=[]
 for w0 in (b,c):
  m0=w0-a;m0-=np.median(m0[sand]);m1=cv2.GaussianBlur(m0,(0,0),1.82)
  vals.append([np.mean(m1[neck]<-15.),np.mean(m1[neck]>12.),np.percentile(abs(m1[neck]),97),np.mean(abs(m0[neck])>6.)])
 r.append(vals)
base,new=np.median(r,axis=0);print('Dark events, bright events, p97, remaining effect',np.round([base,new],4))
assert new[0]<base[0]*.63 and new[1]<base[1]*.83 and new[2]<base[2]*.74,'still an unnaturally strong shoulder'
assert new[3]>.058 and new[2]>5.,'lost the contact'
