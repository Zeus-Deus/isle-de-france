"""The dry stair from the fourth share. Verify exported triangles against
both occupied floors of the original survey. Run on a joined garden build.
"""
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
art=Path(sys.argv[1])


def faces(key):
    p=art/('SM_'+key+'.bin')
    assert p.is_file(),('missing fabric',key)
    v,t=load(p);f=v[t,:3].astype(float)
    a,b,c=f.transpose(1,0,2);n=np.cross(b-a,c-a)
    assert np.unique(t).size==len(v) and np.isfinite(v).all(),key
    assert (np.einsum('ijk,ik->ij',v[t,3:6],n)>0.).all(),key
    return f


def clear(f,low,high):
    near=(f.min(1)<high).all(1)&(f.max(1)>low).all(1)
    assert not near.any(),('blocked by stone',low,high,int(near.sum()),f[near].mean(1)[:2])


# Leave room for the shoulders as well as a clear eye. On the old wall the
# same body check hits the backing bank, not only the ornament in front.
street=faces('MeasureStreet')
clear(street,(107.46,8.17,.37),(109.68,9.87,2.52))
stair=faces('FreightStair');street_below=faces('Undercroft')
work=np.concatenate((stair,street_below,street,faces('Headworks'),faces('DryGardenBody')))
clear(work,(107.46,8.17,.37),(109.96,9.87,2.52))
clear(work,(103.35,-10.16,-3.47),(105.83,10.46,-1.34))
clear(work,(105.51,-2.95,-3.47),(109.97,-1.49,-1.34))
clear(work,(108.61,-3.18,-3.47),(109.97,-.86,-1.34))
clear(work,(108.61,7.7,.37),(109.97,10.01,2.52))
# Test each tread, not just the head at the two landings. Split the main
# load-bearing blocks from any ribs several metres up the hallway.
left,right=work.min(1),work.max(1)
shaft=work[(left[:,0]<110.)&(right[:,0]>108.54)&(left[:,1]<7.78)&(right[:,1]>-1.10)]
for j in range(24):
    lip=7.65-.36*j;z=.32-.16*(j+1)
    clear(shaft,(108.61,lip-.335,z+.033),(109.97,lip-.025,z+2.20))


# A point with no horizontal component cannot use a riser as a floor.
a,b,c=work.transpose(1,0,2);u=b-a;v=c-a
cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
det=cross(u,v);ok=det>1.e-10
a,u,v,det,lo,hi=(w[ok]for w in (a,u,v,det,left,right))


def top(x,y,z):
    idx=(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)&(lo[:,2]<z+.04)&(hi[:,2]>z-.045)
    d=np.array([x,y])-a[idx,:2];s=cross(d,v[idx])/det[idx];t=cross(u[idx],d)/det[idx]
    use=(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.+1.e-7)
    return np.max(a[idx,2]+s*u[idx,2]+t*v[idx,2],where=use,initial=-100.)


feet=[]
for j in range(24):
    for dx in np.linspace(-.55,.55,11):
        for dy in (-.11,0.,.11):
            x=109.29+dx;y=7.65-.36*(j+.5)+dy;z=.32-.16*(j+1)
            delta=top(x,y,z)-z;assert -.009<delta<.003,('missing tread',j,x,y,delta)
            feet.append(delta)
for z,A,B in [(.32,(107.39,9.02),(109.72,9.02)),(.32,(109.29,9.83),(109.29,7.70)),
              (-3.52,(109.29,-.89),(109.29,-2.94)),(-3.52,(109.71,-2.22),(104.87,-2.22)),
              (-3.52,(103.63,-9.93),(103.63,10.23)),(-3.52,(105.06,-9.93),(105.06,10.23)),
              (-3.52,(105.54,-9.93),(105.54,10.23))]:
    for x,y in np.linspace(A,B,97):
        heights=[top(x+i,y+j,z)for i,j in ((-.058,.022),(.071,-.034),(0.,0.))]
        assert -.023<max(heights)-z<.005,('lost landing',x,y,z,heights)
# Real rock is sloping over the eastern cheek. All four neighbouring grid
# heights must admit every vertex, including the inaccessible structural fill.
cave=np.fromfile(root/'Content/Field/Tongue.cave','<i2',offset=24).reshape(609,193,2)*.01
for f in [stair,street_below]:
    xyz=f.reshape(-1,3);x,y=np.floor(xyz[:,:2]*4+96).astype(int).T
    for i,j in ((0,0),(1,0),(0,1),(1,1)):
        cap,bed=cave[x+i,y+j].T
        assert np.min(cap-xyz[:,2])>.32 and np.min(xyz[:,2]-bed)>.16,('outside shell',np.min(cap-xyz[:,2]),np.min(xyz[:,2]-bed))
print('Both turns, the lower aisle and 24 rises. Tread samples',len(feet),'residual mm',np.round([min(feet)*1000,max(feet)*1000],3))
