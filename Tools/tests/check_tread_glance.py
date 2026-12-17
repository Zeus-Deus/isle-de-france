"""Reproject the two old impressions onto the recorded eyes. Improve the
toe clusters without turning the whole age-worn step into a black trench."""
from pathlib import Path
import sys,cv2,numpy as np,csv,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
import terrain

def measure(p):
 m=json.loads((p/'take.json').read_text());assert m['route']=='feet' and m['w']==1920 and m['h']==1080
 r=next(csv.DictReader((p/'route.csv').open()));eye=np.array([float(r[k])for k in ('eyex','eyey','eyez')])*.01
 yaw,pitch,roll=np.deg2rad([float(r[k])for k in ('yaw','pitch','roll')]);v=np.array([np.cos(yaw),np.sin(yaw),0.]);u=np.array([-v[1],v[0],0.]);z=np.array([0.,0.,1.]);f=v*np.cos(pitch)+z*np.sin(pitch);up=z*np.cos(pitch)-v*np.sin(pitch);right=u*np.cos(roll)-up*np.sin(roll);up=np.cross(f,right)
 img=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f');base=cv2.GaussianBlur(img,(0,0),12.)-img
 a,b=np.mgrid[-.15:.15:.002,-.063:.063:.002];results=[]
 for idx in (28,29):
  x,y,t,s,q=list(terrain.old_tracks())[idx];xx=x+a*np.cos(t)-b*np.sin(t);yy=y+a*np.sin(t)+b*np.cos(t)
  pos=np.stack([xx,yy,terrain.sand(xx,yy)],axis=2)-eye;scale=960./np.tan(np.deg2rad(44))/(pos@f)
  px=(960.+(pos@right)*scale).astype('f');py=(540.-(pos@up)*scale).astype('f');assert px.min()>0 and px.max()<760 and py.min()>0 and py.max()<1080
  im=cv2.remap(base,px,py,cv2.INTER_LINEAR)
  pads=(a>.084)&(a<.125)&(abs(b)<.050);toe=cv2.GaussianBlur(im,(0,0),1.25)-cv2.GaussianBlur(im,(0,0),4.6)
  results.append([np.std(toe[pads]),np.percentile(im[pads],95),np.mean(im>56),np.std(im[(a<-.044)&(abs(b)<.047)])])
 return np.mean(results,axis=0),r
p,q=map(Path,sys.argv[1:]);a,u=measure(p);b,v=measure(q); assert all(abs(float(u[k])-float(v[k]))<.01 for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
print('Two steps; toe articulation, dark pad, black share, heel texture:',a.round(4),b.round(4));assert b[0]>a[0]*1.17 and b[1]>a[1]*1.12,'lost toe relief'
assert b[2]<.04 and .83*a[3]<b[3]<1.49*a[3],'steep edges or buried heel'
