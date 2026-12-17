"""Evidence for the filao understory: visible new geometry and a matching
local litter field that does not spill down to the barefoot trail or the sea."""
from pathlib import Path
import json,sys,numpy as np,cv2
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());m=json.loads((p/'manifest.json').read_text());g=Ground(p)
roots=np.asarray([r[:2]for s in plan['stands']if s['collision'] and s['mesh'].endswith('Bark')for r in s['poses']])*.01
q=np.asarray([r for s in plan['stands']if s['mesh'].startswith('SM_Curl')for r in s['poses']]);print('Curled leaf / blade fragments',len(q));assert 650<len(q)<3800,'missing curled leaf litter'
x,y,z=q[:,:3].T*.01;h=g.height(x,y);d=cKDTree(roots).query(q[:,:2]*.01)[0];assert np.mean(d<3.6)>.21 and np.percentile(y-coast(x),1)>5.2
assert np.max(abs(h-z))<.006 and np.mean(z<h)>.94,'pivot not seated'
mesh=[a for a in m['meshes'] if a['name'].startswith('SM_Curl')];assert len(mesh)>=7
for a in mesh:
 f=p/a['file'];_,n,t,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));assert .055<np.ptp(v[:,0])<.63 and .001<np.ptp(v[:,2])<.075 and t>=80
img=cv2.imread(str(p/'T_Drift.png'),-1);b=img[:,:,0]/255.;x=np.arange(4096)/32.-64;y=np.arange(2048)/32.-36;bar=y[:,None]-coast(x)[None,:];sub=np.s_[::4,::4];wet=np.mean(b[(bar>0.)&(bar<4.2)]);xx,yy=np.meshgrid(x[::4],y[::4]);r=cKDTree(roots).query(np.vstack([xx.ravel(),yy.ravel()]).T)[0].reshape(xx.shape);zone=(r<1.6)&(r>.38)&(abs(xx)<28)&(bar[sub]<19.3);close=b[sub][zone];open_=b[sub][(r>4.5)&(bar[sub]<10)&(bar[sub]>5.2)];print('Upper beach fibre weight vs open, wet',np.percentile(close,[10,50,90]),np.mean(open_),wet);assert np.median(close)>.48 and np.std(close)>.085 and np.mean(open_)<.18 and wet<.022
tex=cv2.imread(str(p/'T_Thatch.png'),-1);assert tex is not None and tex.shape==(2048,2048,4);assert tex[:,:,3].std()>60 and tex[:,:,0].std()>24
block=next(v for v in m['materials'] if v['name']=='M_Calcite')['blocks'][0];assert block['inputs'].get('Thatch')=='T_Thatch' and 'needlebeds' in block['code']
