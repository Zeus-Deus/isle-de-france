"""One geometric pressure witness under each *current* planted foot. Not an art
test of the old barefoot trails or a test of the retained personal wake behind us."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['route']==n['route']=='feet' and m['w']==n['w']==1920 and m.get('plant')==1 and n.get('plant')==0,'missing current planted-sole comparison'
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(r[k]==s[k]for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
x,y=[cv2.imread(str(d/'view_00000.png')).astype('f')for d in(p,q)]
legs=list(csv.DictReader((p/'footing.csv').open()));assert legs==list(csv.DictReader((q/'footing.csv').open())) and len(legs)==2
h,w=x.shape[:2];yaw,pit,roll=np.deg2rad([float(r[k])for k in ('yaw','pitch','roll')]);v=np.array([np.cos(yaw),np.sin(yaw),0]);u=np.array([-v[1],v[0],0]);z=np.array([0,0,1.]);f=v*np.cos(pit)+z*np.sin(pit);up=z*np.cos(pit)-v*np.sin(pit);right=u*np.cos(roll)-up*np.sin(roll);up=np.cross(f,right)
eye=np.array([float(r[k]) for k in ('eyex','eyey','eyez')]);Y,X=np.mgrid[:h,:w];rays=f+((X-w/2)[:,:,None]*right-(Y-h/2)[:,:,None]*up)*np.tan(np.deg2rad(44))/(w/2)
delta=(x-y)@np.array([.072,.715,.213]);field=np.zeros((h,w),bool)
for i in legs:
 point=np.array([float(i[k])for k in 'xyz']);a=np.deg2rad(float(i['yaw']));dx,dy,dz=(rays*((point[2]-eye[2])/rays[:,:,2])[:,:,None]+eye-point).transpose(2,0,1)
 near=(abs(dx*np.cos(a)+dy*np.sin(a)-6.6)<17.9)&(abs(dy*np.cos(a)-dx*np.sin(a))<8.5);field|=near
 val=delta[near];area=(abs(val)>7).mean();print('leg',i['leg'],'modified fraction, dark and lifted sand',round(area,4),np.round(np.percentile(val,[1,99]),2));assert .009<area<.48 and np.percentile(val,1)<-7,'floating or overly broad shoe shadow'
assert np.mean(abs(delta[~field])>7)<.001 and np.mean(abs(delta[~field]))<.7,'unrelated view change'
