"""A low gate does not buy passage through solid rock. Check the real clearance under both arches."""
import sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
p=Path(sys.argv[1])

def geometry(name):
    v,t=load(p/(name+'.bin'));f=v[t,:3].astype(float);a,b,c=f.transpose(1,0,2)
    n=np.cross(b-a,c-a);assert (np.einsum('ijk,ik->ij',v[t,3:6],n)>0.).all(),name
    assert np.unique(t).size==len(v) and np.isfinite(v).all(),name
    return f
wall=geometry('SM_DryGardenBody')

def clear(f,x,X,y,Y,z=.36,Z=2.44):
    hit=(f.min(1)<[X,Y,Z]).all(1)&(f.max(1)>[x,y,z]).all(1)
    assert not np.any(hit),('obstructed',x,X,y,Y,hit.sum(),f[hit].mean(1)[:2])

def entries(f):
    clear(f,101.38,104.76,-6.84,-5.90)
    clear(f,101.38,104.76,-2.61,-1.39)
entries(wall)
for name in ('SM_MeasureStreet','SM_Charge','SM_Headworks','SM_DryGardenTools'):
    f=geometry(name);entries(f)
    clear(f,103.51,105.43,-10.93,10.81)
    for y,Y in ((-10.93,-8.04),(7.30,10.81)):clear(f,103.71,107.72,y,Y)
# The tower must have real paving all the way through from the garden.
# Test even the on-axis ashlar joints, not only the middle of each flag.
fixed=np.concatenate((wall,geometry('SM_MeasureStreet')))
mask=(fixed[:,:,2].max(1)>.295)&(fixed[:,:,2].min(1)<.34)&(fixed[:,:,0].max(1)>101.)
a,b,c=fixed[mask].transpose(1,0,2);u=b-a;v=c-a
cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
det=cross(u,v);ok=det>1.e-10
a,u,v,det=(part[ok]for part in (a,u,v,det))
def bear(x,y):
    d=np.array([x,y])-a[:,:2];s=cross(d,v)/det;t=cross(u,d)/det
    on=(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.+1.e-7)
    return np.max(a[on,2]+u[on,2]*s[on]+v[on,2]*t[on],initial=-10.)
count=0
for start,end in [((101.38,-6.32),(104.75,-6.32)),((101.38,-2.),(104.75,-2.)),
                  ((104.75,-10.8),(104.75,10.6)),((103.70,-10.8),(103.70,10.6)),
                  ((105.24,-10.8),(105.24,10.6)),((104.75,-8.37),(107.53,-8.37)),((104.75,7.65),(107.53,7.65))]:
    for x,y in np.linspace(start,end,113):
        samples=[bear(x+i,y+j)for i,j in [(-.09,-.07),(.09,.07),(0.,0.)]]
        assert .301<=max(samples)<=.335,('support',x,y,samples)
        count+=1
cave=np.fromfile(root/'Content/Field/Tongue.cave','<i2',offset=24).reshape(609,193,2)*.01
flat=geometry('SM_MeasureStreet').reshape(-1,3)
idx=np.floor(flat[:,:2]*4+96).astype(int);x,y=idx.T
for i,j in [(0,0),(1,0),(0,1),(1,1)]:
    cap,bed=cave[x+i,y+j].T
    assert (cap>flat[:,2]+.32).all() and (bed<flat[:,2]-.16).all(),('street breaches natural shell',np.min(cap-flat[:,2]),np.min(flat[:,2]-bed))
print('Street: both apertures clear, sealed within the surveyed shell,',count,'footing stations.')
