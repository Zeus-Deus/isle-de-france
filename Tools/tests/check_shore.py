"""Verify expected domain, grade and intersections on the authored terrain and water."""
from pathlib import Path
import sys
import numpy as np
here=Path(__file__).resolve().parents[1]/'coast'
sys.path.insert(0,str(here))
assert (here/'terrain.py').exists(),'missing topographic shore'
from terrain import coast,sand,footfall,shore_mesh
x=np.linspace(-65,65,257);edge=coast(x)
assert abs(coast(0))<.05 and np.ptp(edge)>1.5
assert np.max(np.abs(sand(x,edge)))<.02
assert np.max(sand(x,edge-4))<-.19
assert np.min(sand(x,edge+8))>.44
assert np.median(sand(x,edge+16))>1.0
assert np.all(sand(x,edge-1000)<-20)
assert np.all(sand(x,edge-70)>-6)
assert np.max(np.abs(np.diff(sand(x,edge+3))))<.14
for s in (-1,1):
    xx,yy=np.mgrid[-.2:.2:.003,-.1:.1:.003]; a=footfall(xx,yy,s)
    assert a.max()>.0015 and a.min()<-.009
    assert np.abs(a[[0,-1]]).max()<.0001
p,t,uv,aux=shore_mesh(np.linspace(-4,4,50),np.linspace(-5,5,45),False)
norm=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
assert norm[:,2].min()>0 and np.abs(p[:,2]-sand(p[:,0],p[:,1])).max()<.04
print('Shore profile, depths, winding, grade and footprint relief OK')
