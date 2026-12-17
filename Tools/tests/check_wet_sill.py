"""Feathered intertidal rim. Select the same ground, shade, water and
nearby exposed rock points before accepting a new rock material."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1344 and m['frames']==n['frames']==151 and m['route']==n['route']=='basalt'
rows=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
s=[]
for j in range(0,m['frames'],3):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f') for path in(p,q)];dl=(t-c)@np.float32([.072,.715,.213]);solid=(c.mean(2)<88.)&(c.min(2)>7);solid[:124]=False;solid[536:]=False
 drift=np.abs(dl)[solid];s.append([np.mean(drift>9.),np.mean(dl[solid]<-7.),np.mean(dl[solid]>14.),np.mean(t.mean(2)[solid]<5),np.median(abs(dl[617:731,111:755]))])
u=np.array(s);print('Changed, darkened, glints, crushed, dry control',np.round(np.percentile(u,[5,50,95],axis=0),4))
assert np.median(u[:,0])>.018 and np.percentile(u[:,1],90)>.012 and np.percentile(u[:,2],95)>.002,'no visible saturated rim and returning glints'
assert np.mean(u[:,3])<.009 and np.median(u[:,4])<2 and np.ptp(u[:,0])>.008,'crush, sand spill or static border'
