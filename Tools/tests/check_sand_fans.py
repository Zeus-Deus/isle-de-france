"""Two distinct sand scales. The displaced mesh must survive sculpt and
collision, the lower foreshore at the old marks must remain untouched. Compare
world samples not heights in differently ordered vertex lists.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
p,q=map(Path,sys.argv[1:]);a,b=Ground(p),Ground(q)
x,y=np.mgrid[-18:21:.045,1.3:12.9:.045];s=y.copy();y+=coast(x)
r=b.height(x,y)-a.height(x,y);mask=(s>3.5)&(s<10.0);u=r[mask];dist=np.percentile(abs(u)*1e3,[25,50,90,99,100]);print('New features, absolute height delta mm',dist)
assert np.max(abs(r[s<2.35]))<.00005 and 2.8<dist[1]<8.5 and 8.5<dist[2]<16.8 and dist[-1]<24.,'no upper wind forms, coarse lumpy sand or drifts across the wet line'
slopes=np.hypot(*np.gradient(r,.045));assert .074<np.percentile(slopes[mask],92)<.21 and slopes.max()<.42
# Reconstruct the triangle surface from the collision vertices at the visual sample positions.
f=q/'SM_Contact.bin';_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18))
z=v[(v[:,12]>3.26)&(v[:,12]<11.4)&(abs(v[:,0])<24.)];g=b.height(z[:,0],z[:,1]);gap=abs(g-z[:,2]);print('Collision discrepancy p95/99, mm',np.percentile(gap*1e3,[95,99]));assert np.percentile(gap,99)<.0057
