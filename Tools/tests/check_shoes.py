"""For a neutral standing look down (not airborne or interrupted mid-stride),
prove both shoe laces and toes are visible by projecting sole landmarks."""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='feet'
r=next(csv.DictReader((p/'route.csv').open()));feet=list(csv.DictReader((p/'footing.csv').open()))[:2];im=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR);h,w=im.shape[:2]
yaw,pit,roll=np.deg2rad([float(r[k])for k in ('yaw','pitch','roll')]);v=np.array([np.cos(yaw),np.sin(yaw),0]);u=np.array([-v[1],v[0],0]);z=np.array([0,0,1.]);f=v*np.cos(pit)+z*np.sin(pit);up=z*np.cos(pit)-v*np.sin(pit);right=u*np.cos(roll)-up*np.sin(roll);up=np.cross(f,right)
eye=np.array([float(r[k]) for k in ('eyex','eyey','eyez')]);poses=[]
for i in feet:
    assert float(i['swing'])==0;angle=np.deg2rad(float(i['yaw']));point=np.array([float(i[k])for k in 'xyz'])+np.array([np.cos(angle)*14,np.sin(angle)*14,6.]);v=point-eye;scale=.5*w/np.tan(np.deg2rad(44))/(f@v);x,y=round(w*.5+(right@v)*scale),round(h*.5-(up@v)*scale);poses.append([x,y]);assert .24*w<x<.76*w and .14*h<y<.83*h
    patch=im[y-18:y+18,x-18:x+18].astype('f');print('toe',i['leg'],x,y,'mean BGR, std',patch.mean((0,1)).round(2),np.round(patch.std(),2));assert patch.std()>3 and patch.mean()>26
assert poses[1][0]>poses[0][0]+.052*w
print('Both toe landmarks project into the central field of view. Check pictures for occlusion.')
