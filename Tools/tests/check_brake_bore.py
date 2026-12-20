"""Vertical sweeps through the actual pavement, counter and both hood rails.
Usage: check_brake_bore.py STONE [IRON]. Neither a clear point on the
carrier's path nor an unobstructed view proves a sling fits in the shaft.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def faces(d,key):
    p=d/('SM_'+key+'.bin');v,t=load(p)
    f=v[t,:3].astype(float);a,b,c=f.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    assert np.isfinite(v).all() and len(np.unique(t))==len(v)
    assert (np.einsum('ijk,ik->ij',v[t,3:6],n)>0.).all(),key
    return f


def clear(band,name,low,high):
    hit=(band.min(1)<high).all(1)&(band.max(1)>low).all(1)
    assert not hit.any(),(name,'blocks freight',int(hit.sum()),band[hit].mean(1)[:2])


def test(stone,iron):
    solid=['MeasureStreet','Headworks','Undercroft','FreightStair','DryGardenBody']
    for key in solid:
        f=faces(stone,key)
        clear(f,key,(105.891,5.697,-2.671),(106.372,6.878,1.321))
    # The stair belongs against rock. Only the pocket behind the far
    # counter was opened. Require bed and upper flag either side of it.
    f=faces(stone,'MeasureStreet');a,b,c=f.transpose(1,0,2)
    u=b-a;v=c-a
    cross=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
    det=cross(u,v);far=(f[:,:,2].max(1)<.34)&(f[:,:,2].min(1)>-.64)&(abs(det)>1.e-10)
    a,u,v,det=(part[far]for part in (a,u,v,det))
    for y in np.linspace(5.62,6.99,51):
        for x in (105.73,106.535,106.953):
            s=np.array([x,y])-a[:,:2];h=cross(s,v)/det;k=cross(u,s)/det
            hit=(h>=0.)&(k>=0.)&(h+k<=1.)
            z=a[hit,2]+h[hit]*u[hit,2]+k[hit]*v[hit,2]
            assert len(z)>=2 and z.max()>.30 and z.min()<-.619,('unmade edge',x,y,z)
    dock=faces(iron,'SlingDock')
    # Moving upper runner ends within the hood. A post may not go
    # through a timber knee, and neither rail may follow the sling down.
    clear(dock,'far hood',(106.041,5.767,.95),(106.289,6.193,1.47))
    clear(dock,'return line',(105.939,5.96,.95),(105.98,6.,2.8))
    for key in ('FilterSling','ClayDisc'):
        points=faces(iron,key).reshape(-1,3)
        assert (np.max(abs(points[:,:2]),0)<[.1211,.2101]).all()
    print('Unbroken fall for both trays; no hood, slab, ashlar or heel in the way.')


if __name__=='__main__':test(Path(sys.argv[1]),Path(sys.argv[-1]))
