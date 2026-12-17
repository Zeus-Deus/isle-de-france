"""A mounded, low floor tied to root geometry. Validate shaded and open ground,
the contact proxy, and the actual standing-height UE assets, never a preview mesh."""
from pathlib import Path
import sys,json,numpy as np,cv2
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
import terrain,geology
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());g=Ground(p)
roots=np.array([r[:2]for s in plan['stands'] if s['mesh'].startswith('SM_Filao') and s['mesh'].endswith('Bark') and s['collision'] for r in s['poses']])*.01
u=g.g.reshape(-1,3).astype(float);x,y,z=u.T;b=y-terrain.coast(x);keep=(b>7.7)&(b<18.)&(abs(x)<26.)
x,y,z,b=[t[keep]for t in (x,y,z,b)]
r=cKDTree(roots).query(np.vstack([x,y]).T)[0]
h=z-terrain.sand(x,y)-geology.dune(x,y)*terrain.smooth(.6,3,b)*(1.-terrain.smooth(7,13,b))
a=h[(r>.38)&(r<1.46)];d=h[r>4.5];print('Median, upper decile and max extra relief near roots / in open sand (mm):',*[np.round(np.percentile(v*1000,[50,90,100]),2)for v in (a,d)])
assert np.median(a)>.007 and .016<np.percentile(a,90)<.063 and max(abs(a))<.083 and np.median(abs(d))<.009, 'flat substrate at the roots'
f=p/'SM_Contact.bin';_,n,_,_=np.fromfile(f,'<u4',4);v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))[:,:3].astype(float);x,y,z=v.T;b=y-terrain.coast(x);o=(b>7.7)&(b<14.)&(abs(x)<24.);e=abs(g.height(x[o],y[o])-z[o]);print('Contact vs visual p50,95,99 mm',1000*np.percentile(e,[50,95,99]));assert np.percentile(e,99)<.0074 and e.max()<.022
