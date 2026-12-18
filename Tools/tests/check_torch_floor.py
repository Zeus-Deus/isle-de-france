"""Compare a dark swim with the sealed, hand-lit run at the same actual pose.

Screen-space region follows the measured lamp lip, not the camera. Measure
only floor below the diver; reject a blanket grade by comparing a ring.
"""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
p,q=map(Path,sys.argv[1:]);m=json.loads((q/'take.json').read_text());h,w=m['h'],m['w']
assert m['frames']==json.loads((p/'take.json').read_text())['frames'] and m['route']=='reeftrip'
read=lambda path,key:list(csv.DictReader((path/(key+'.csv')).open()))
g,r,l,s=[read(q,key)for key in ('gauge','route','launch','dive')];b=read(p,'route')
assert all(x[t]==y[t] for x,y in zip(r,b)for t in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun','driver'))
angle=lambda a:Rotation.from_euler('ZYX',[float(a['yaw']),-float(a['pitch']),-float(a['roll'])],degrees=True)
v=lambda a,k:np.array([float(a[k+t])for t in 'xyz'])
view=lambda path,j:np.memmap(path/('view_%05d.bgra'%j),'u1','r',shape=(h,w,4))[:,:,:3]
raw=[];off=[]
for j,a in enumerate(g):
 if not int(a['beam_on']) or float(a['power'])<.95:continue
 origin=v(a,'beam');d=v(a,'ray');floor=100.*float(s[j]['ground'])
 if d[2]>-.43 or float(a['read'])>.17:continue
 span=(floor-origin[2])/d[2]
 if not (65.<span<560.):continue
 x,y,z=angle(r[j]).inv().apply(origin+span*d-v(r[j],'eye'));scale=w*.5/np.tan(np.deg2rad(float(l[j]['lens']))*.5)
 if x<=0.:continue
 u,v0=round(w*.5+scale*y/x),round(h*.5-scale*z/x);R=int(np.clip(.063*scale*span/x,21,65));
 if u<4*R or v0<4*R or u>=w-4*R or v0>=h-4*R:continue
 box=np.s_[v0-4*R:v0+4*R,u-4*R:u+4*R];a0,a1=[view(f,j)[box].astype('f') for f in (p,q)];dl=(a1-a0)@np.array([.072,.715,.213]);Y,X=np.ogrid[-4*R:4*R,-4*R:4*R];rr=np.hypot(X,Y)/R
 inner=np.median(dl[rr<.88]);ambient=np.median(dl[(rr>3.32)&(rr<3.96)]);raw.append((j,u,v0,span,inner,ambient));off.append(inner-ambient)
print('lit bare-bed frames',len(raw),'sample',np.round(raw[::max(1,len(raw)//5)],2))
assert len(raw)>=3,'turn down long enough to show the floor before checking pressure'
print('local luma difference vs outlying ring',np.percentile(off,[5,50,95]).round(2))
assert np.median(off)>9.,'no readable moving spot in broad daylight'
