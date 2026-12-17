"""Locate existing prints in a full-resolution feet view by projecting the
recorded camera onto the actual survey. Legacy pixel rectangles can hit a
trouser leg or a twig. Use the same two visible tracks and same physical border.
"""
from pathlib import Path
import sys,cv2,numpy as np,csv,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
import terrain

def measure(p):
 m=json.loads((p/'take.json').read_text());assert m['route']=='feet' and m['w']==1920 and m['h']==1080
 r=next(csv.DictReader((p/'route.csv').open()));eye=np.array([float(r[k])for k in ('eyex','eyey','eyez')])*.01
 yaw,pitch,roll=np.deg2rad([float(r[k])for k in ('yaw','pitch','roll')]);v=np.array([np.cos(yaw),np.sin(yaw),0.]);u=np.array([-v[1],v[0],0.]);z=np.array([0.,0.,1.]);f=v*np.cos(pitch)+z*np.sin(pitch);up=z*np.cos(pitch)-v*np.sin(pitch);right=u*np.cos(roll)-up*np.sin(roll);up=np.cross(f,right)
 img=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_GRAYSCALE);base=cv2.medianBlur(img,61).astype('f')-img
 a,b=np.mgrid[-.15:.15:.002,-.063:.063:.002];results=[]
 for idx in (28,29):
  x,y,t,s,q=list(terrain.old_tracks())[idx];xx=x+a*np.cos(t)-b*np.sin(t);yy=y+a*np.sin(t)+b*np.cos(t)
  pos=np.stack([xx,yy,terrain.sand(xx,yy)],axis=2)-eye;scale=960./np.tan(np.deg2rad(44))/(pos@f)
  px=(960.+(pos@right)*scale).astype('f');py=(540.-(pos@up)*scale).astype('f');assert px.min()>0 and px.max()<760 and py.min()>0 and py.max()<1080
  im=cv2.remap(base,px,py,cv2.INTER_LINEAR)
  heel=im[(a<-.06)&(abs(b)<.04)];toe=im[(a>.078)&(abs(b)<.054)];results.append([(im>47).mean(),im.std(),np.percentile(heel,96),np.percentile(toe,96),np.percentile(-im,95)])
 return np.array(results),r
p,q=map(Path,sys.argv[1:]);a,u=measure(p);b,v=measure(q);assert all(abs(float(u[k])-float(v[k]))<.9 for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
print('Two worn prints. Steep share, sigma, heel, toe, rim:',a.round(3),b.round(3));assert b[:,0].mean()<a[:,0].mean()*.68,'trench-like aged print walls'
assert np.min(b[:,1])>8 and np.min(b[:,2])>14 and np.min(b[:,3])>11 and np.min(b[:,4])>7,'anatomical impression lost'
