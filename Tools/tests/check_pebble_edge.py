"""Keep the most troublesome control grounded to the same material. No
moving camera, no dry-berm or reflected-sky gain to fake dark rock contact."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1344 and m['route']==n['route']=='basalt' and m['frames']==n['frames']==151
rows=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
r=[]
for j in range(0,m['frames'],5):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f') for path in(p,q)];dl=(t-c)@np.float32([.072,.715,.213]);solid=((c.mean(2)<88.)&(np.ptp(c,axis=2)<53)).astype('u1');solid=cv2.morphologyEx(solid,cv2.MORPH_OPEN,np.ones((9,9),'u1'));near=cv2.dilate(solid,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(51,51)))
 light=(c[:,:,2]>c[:,:,0]+4)&(c.mean(2)>93.);band=light&(near==1)&(solid==0);band[:309]=False;band[654:]=False
 drift=dl[band];r.append([np.mean(drift<-7.),np.mean(drift>5.),np.mean(abs(drift)>12.),np.median(abs(dl[655:740,100:564])),np.median(abs(dl[63:181,660:960]))])
u=np.median(r,axis=0);print('Adjacent to rock, darker, lit and high contrast fractions; controls',u.round(4));assert .023<u[0]<.59 and u[1]>.005 and u[2]>.016,'lost shadows around the rock toe or unbroken black ring'
assert max(u[-2:])<1.6,'unrelated change in the bay'
