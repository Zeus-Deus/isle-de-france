"""A true reference area for the matching basalt probe (the top sixth
contains intertidal stones). Use the same angle and action at both ends,
plus an area of dry sand and a known sun sparkle as independent controls.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1344 and m['route']==n['route']=='basalt' and m['frames']==n['frames']==151
assert m['wash_rocks']==1 and n['wash_rocks']==0
rows=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
energy=[];drain=[]
for j in range(0,m['frames'],2):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f') for path in(p,q)];dl=(c-t)@np.float32([.072,.715,.213]);control=dl[617:742,126:754];core=dl[76:445,181:828];step=abs(core)>14.
 energy.append([step.mean(),(core<-13.).mean(),(core>14.).mean(),np.median(abs(control)),np.mean(abs(control)>12.)]);drain.append(cv2.resize(core,(161,92),interpolation=cv2.INTER_AREA))
s=np.array(energy);v=np.percentile(np.std(drain,axis=0),[95,99,99.9]);print('Active, darkening, reflected, dry delta, dry extent, temporal variation',np.round(np.percentile(s,[5,50,95],axis=0),5),np.round(v,3))
assert .004<np.percentile(s[:,0],95)<.21 and np.ptp(s[:,0])>.0035 and np.median(s[:,1])>.001 and np.percentile(s[:,2],90)>.001 and v[2]>5.,'fixed coating or no wet stones'
assert np.median(s[:,3])<1.6 and np.median(s[:,4])<.009,'changed dry sand'
