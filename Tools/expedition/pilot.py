"""Bake the upper envelope of the expedition bathymetry in metres.
No graphics API dependency; use the actual indexed triangles, including the
nonuniform transition at the seaward end of the wading beach.
"""
from pathlib import Path
import sys,struct
import numpy as np
from numba import njit
from assets import load

@njit
def raster(v,t,grid,x0,y0,step):
    height,width=grid.shape
    for i,j,k in t:
        ax,ay,az=v[i,:3];bx,by,bz=v[j,:3];cx,cy,cz=v[k,:3]
        fx=max(0,int(np.ceil((min(ax,bx,cx)-x0)/step)))
        lx=min(width-1,int(np.floor((max(ax,bx,cx)-x0)/step)))
        fy=max(0,int(np.ceil((min(ay,by,cy)-y0)/step)))
        ly=min(height-1,int(np.floor((max(ay,by,cy)-y0)/step)))
        if lx<fx or ly<fy:continue
        ex,ey=bx-ax,by-ay;gx,gy=cx-ax,cy-ay
        det=ex*gy-ey*gx
        if abs(det)<1.e-10:continue
        for y in range(fy,ly+1):
            dy=y0+step*y-ay
            for x in range(fx,lx+1):
                dx=x0+step*x-ax
                b=(dx*gy-dy*gx)/det;c=(ex*dy-ey*dx)/det
                if min(b,c,1.-b-c)<-1.e-6:continue
                z=az+(bz-az)*b+(cz-az)*c
                grid[y,x]=max(grid[y,x],z)

def bake(dest,bed,outer):
    # The covered area includes open sea both sides of the break, the
    # mooring and the diver's shelf, well beyond the notebook bearing.
    origin=(-789.,-1044.);step=.375;nx,ny=2753,2913;scale=.004
    grid=np.full((ny,nx),-1000.,np.float32)
    for art,mesh in ((bed,'SM_Strand'),(outer,'SM_OuterBank'),(outer,'SM_Spit')):
        v,t=load(art/(mesh+'.bin'))
        raster(v,t,grid,origin[0],origin[1],step)
    assert np.isfinite(grid).all()
    count=(grid==-1000.).sum();print('Unsurveyed cells',int(count))
    # Uncharted water is not guaranteed to be deep. A launch should coast
    # to a stop before it; a diver must never be able to fall through it.
    grid[grid==-1000.]=0.
    # A signed 16-bit field clipped the deep end of the apron. Bias from a
    # plane above the highest bank; an out-of-range bed is an authoring error.
    q=np.round((16.-grid)/scale);assert q.min()>0 and q.max()<65535
    q=q.astype('<u2')
    with dest.open('xb') as f:
        f.write(struct.pack('<4sIIffffI',b'SHO2',nx,ny,step,*origin,scale,q.size));q.tofile(f)
    print('Chart',nx,ny,step,origin,float(grid.min()),float(grid.max()),dest.stat().st_size)

if __name__=='__main__':bake(*map(Path,sys.argv[1:]))
