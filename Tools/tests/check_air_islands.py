"""A foam control must not substitute a single display brightness cutoff
for solar energy. These are actual before/after viewport pairs; compare the
same sun trail in both, preserving the old glint measurements separately.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['beach_foam']==1 and n['beach_foam']==0 and m['w']==n['w']==1344 and m['frames']==n['frames']==171
rows=[list(csv.DictReader((d/'route.csv').open())) for d in(p,q)]
assert all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
regions=[];energy=[]
for j in range(0,m['frames'],2):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f') for path in(p,q)]
 section=np.s_[100:626,490:647];y=c[section].min(2);u=t[section].min(2)
 delta=(c-t)@np.float32([.072,.715,.213]);s=np.s_[162:640,760:1240];w=(delta[s]>19.)&(c[s].min(2)>154)&(np.ptp(c[s],axis=2)<35)
 v=cv2.morphologyEx(w.astype('u1'),cv2.MORPH_OPEN,np.ones((2,2),'u1'));a=cv2.connectedComponentsWithStats(v,8)[2][1:,4];g=(a>=4)&(a<124)
 regions.append([w.mean(),g.sum(),a[g].sum()/max(1,a.sum()),max(a,default=0),np.median(abs(delta[634:746,18:568]))]);energy.append([*np.percentile(y,[92,99.5]),*np.percentile(u,[92,99.5]),np.mean((y>221.)&(u>221.))/max(.0001,np.mean(u>221.))])
lo,mid,hi=np.percentile(regions,[10,50,90],axis=0);e=np.median(energy,axis=0);print('Foam area & islands, share, max component, unaffected sand',np.round([lo,mid,hi],4),'Glint median p92, p99.5, no cap p92 & p99.5, preservation',np.round(e,4))
assert .005<mid[0] and hi[0]<.16 and hi[0]>2.*lo[0] and mid[1]>=35 and mid[2]>.37 and mid[3]<1700 and hi[4]<3.,'disconnected from water or too continuous'
assert e[0]>.98*e[2] and e[1]>.986*e[3] and e[3]>226 and e[4]>.81,'sun flecks lost behind foam'
