"""The sand meeting the tree must depend on its actual post-erosion elevation.
This guards the world scale, channel order and registration of the native map."""
from pathlib import Path
import sys,json,numpy as np,cv2
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());g=Ground(p)
m=json.loads((p/'manifest.json').read_text());b=next(k for k in m['materials'] if k['name']=='M_FilaoBark')['blocks'][0]
assert b['inputs'].get('GroundDatum')=='T_Datum' and 'tidalScuff' in b['code'],'root pigment has no knowledge of the sand'
assert next(t for t in m['textures'] if t['name']=='T_Datum')['mode']=='field'
rgba=cv2.imread(str(p/'T_Datum.png'),-1)[:,:,[2,1,0,3]];assert rgba.shape==(1024,4096,4)
plate=(rgba[:,:,0].astype('f')*256+rgba[:,:,1])*(4./65535.)-.5
err=[];coverage=[]
for st in plan['stands']:
 if not st['collision'] or not st['mesh'].endswith('Bark'):continue
 f=p/(st['mesh']+'.bin');_,n,_,_=np.fromfile(f,'<u4',4);v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))[:,:3];v=v[(v[:,2]<.55)&(np.hypot(*v[:,:2].T)>.46)]
 for x,y,z,yaw,pit,roll,sx,sy,sz in st['poses']:
  if abs(x)>5500 or y>2340:continue
  pts=Rotation.from_euler('ZYX',[yaw,-pit,-roll],degrees=True).apply(v[::9]*[sx,sy,sz])+np.array([x,y,z])*.01
  x,y,z=pts.T;a=g.height(x,y);mask=(z>a)&(z<a+.06)
  if mask.sum()==0:continue
  u=np.float32((x[mask]+64.)*32.-.5);w=np.float32((y[mask]+4.)*32.-.5);h=cv2.remap(plate,u,w,cv2.INTER_LINEAR).ravel();err.extend(np.abs(h-a[mask]));coverage.extend(cv2.remap(rgba[:,:,3],u,w,cv2.INTER_LINEAR).ravel())
print('Exposed bark within 6 cm, sample count, p50/95/99 error mm, sediment',len(err),np.round(1000*np.percentile(err,[50,95,99]),3),np.percentile(coverage,[5,50,95]))
assert len(err)>2000 and np.percentile(err,99)<.0025 and np.std(coverage)>12
