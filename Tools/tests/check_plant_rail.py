"""Shell and rung tests against the actual encoded shoes, in launch space."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
coast,gear,trace=map(Path,sys.argv[1:]);raw=trace.read_text().splitlines();q=np.array([list(map(float,r.split()[1:]))for r in raw if r.startswith('p ')])
for j,key in enumerate(('Left','')):
 v,t=load(coast/('SM_ShoeStride'+key+'.bin'));p=v[:,:3].astype(float)*100
 yz=np.unique(np.round(p[:,[0,2]],1),axis=0);assert len(yz)>100
 rows=[]
 for name,mount in [('SM_LaunchLift',(-52,-125.5,11.5)),('SM_LaunchFit',(0,0,0)),('SM_Launch',(0,0,0))]:
    a,b=load(gear/(name+'.bin'));pts=a[:,:3]*100+mount
    select=(abs(pts[:,0]-(-52.+(1.-2*j)*10.1))<5.4)&(pts[:,1]<-47.)&(pts[:,2]<70.)
    if np.any(select):rows.append(pts[select,1:])
 # A thin tread may have all vertices outside the shoe width. Check every
 # intermediate sample across its full YZ extent, not just tread corners.
 for z in np.arange(-43.,54.,24.):
    y,h=np.meshgrid(np.arange(-123.7,-115.,.45),np.arange(z-1.6,z+1.85,.41));rows.append(np.c_[y.ravel(),h.ravel()])
 for y0,y1,z0,z1 in [(-97.2,-85.,64.4,66.3),(-88.8,-65.4,36.8,42.7)]:
    y,h=np.meshgrid(np.arange(y0,y1,.5),np.arange(z0,z1,.5));rows.append(np.c_[y.ravel(),h.ravel()])
 from scipy.spatial import cKDTree
 # Interior of the sole and toe. Exclude only the contact skin (3 mm).
 toe=p[p[:,2]<4.5,0].max(); heel=p[p[:,2]<4.5,0].min()
 assert toe>19. and heel<-6.
 bed=np.vstack(rows);hit=[]
 for i,f in enumerate(q):
    y,z=f[7+2*j:9+2*j];dy=bed[:,0]-y;dz=bed[:,1]-z
    mask=(dy>heel+.6)&(dy<toe-.7)&(dz>.32)&(dz<5.)
    if np.any(mask):hit.append((i,round(f[0],3),round(y,2),round(z,2),bed[mask][0].round(1)))
 print('shoe',j,'interferences',len(hit),'first',hit[:2]);assert not hit
print('Sole proxy clear of the rung and transfer pads in both directions')
