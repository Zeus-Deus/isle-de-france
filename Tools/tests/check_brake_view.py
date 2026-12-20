"""Bench view of actual moving freight. No credits at the staff hood in sight.
Usage: check_brake_view.py STONE IRON [HATCH_TRACE]. Survey metres.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from check_brake_fit import load


def sees(f,eye,point):
    lo=np.minimum(eye,point)-1.e-6;hi=np.maximum(eye,point)+1.e-6
    faces,minimum,maximum=f
    chosen=faces[(minimum<hi).all(1)&(maximum>lo).all(1)]
    a,b,c=chosen.transpose(1,0,2);u=b-a;v=c-a
    h=np.cross(point-eye,v);s=eye-a;w=np.cross(s,u)
    dot=lambda x,y:(x*y).sum(-1)
    det=dot(h,u);valid=abs(det)>1.e-10
    # Parallel faces cannot intersect the open ray. Exclude them before
    # division: even a masked sum of two infinite barycentrics is invalid.
    denom=det[valid]
    i=dot(h,s)[valid]/denom;j=dot(point-eye,w)[valid]/denom;d=dot(w,v)[valid]/denom
    return not ((i>=0)&(j>=0)&(i+j<=1.)&(d>1.e-6)&(d<.99999)).any()


def test(stone,iron,trace=None):
    portal=[]
    for root,n in [(iron,'FreightFrame'),(stone,'Undercroft')]:
        p,t=load(root,n);f=p[t];near=(f.min(1)<[107.56,8.5,-1.45]).all(1)&(f.max(1)>[105.76,3.8,-2.61]).all(1)
        portal.append(f[near])
    f=np.vstack(portal);shell=f,f.min(1),f.max(1)
    # The ivory lip, the near post and the pressing hand's opposite pin
    # must all be hidden by the receiving cabinet before it lets go.
    spots=[[x,y,z] for x in (103.61,104.67,105.55) for y in np.linspace(3.95,8.36,19) for z in (-1.99,-1.90,-1.82)]
    def lip(x):
        return np.array([[x+dx,5.98+dy,z-2.514] for dx,dy,z in [(-.12,0.,.019),(-.097,-.039,.102),(-.097,.039,.102),(-.013,.185,.139),(-.013,-.185,.139),(-.016,0.,.113)]])
    def visible(at,eyes):
        return np.array([sum(sees(shell,np.array(e),p) for p in lip(at)) for e in eyes])
    open_view=visible(106.165,[(104.97,y,-1.90)for y in (5.43,5.53,5.64,6.26,6.38,6.46)])
    if trace is not None:
        # Use the actual last loaded pose for each stack, not an assumed
        # closing time. The plate alone never counts as seeing a delivery.
        sample=np.loadtxt(trace);assert sample.shape[1]==9
        stop=np.stack([sample[(sample[:,0]==n)&(sample[:,3]==n)][-1] for n in (1,2)])
        assert np.all(stop[:,2]==4) and np.all(stop[:,8]>107.239)
        assert np.array_equal(stop[0,5:8],stop[1,5:8])
        p,t=load(iron,'FreightHatch');f=np.vstack([f,p[t]+stop[0,5:8]])
        shell=f,f.min(1),f.max(1)
    loaded=visible(107.239,spots)
    print('open views',open_view,'visible last loaded points',loaded.sum(),'of',len(spots)*6,flush=True)
    assert open_view.max()>=5 and open_view.sum()>=16,'the side of the bench must read'
    assert not loaded.any(),('visible at handoff',spots[int(loaded.argmax())],loaded.max())


if __name__=='__main__':test(*map(Path,sys.argv[1:]))
