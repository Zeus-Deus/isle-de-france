"""Creased, broken ridges of sand pushed clear of each walking sole.
Use the actual last and the same calcite shading as the beach, not a coloured decal.
Metres throughout except the shoe maker's spline, which is in millimetres.
"""
from pathlib import Path
import sys,importlib.util
import numpy as np
from scipy.ndimage import gaussian_filter1d
from mesh import grid,encode


def bank(d):
    root=Path(__file__).resolve().parents[1]
    module=importlib.util.spec_from_file_location('coastal_kit',root/'stride'/'generate.py')
    kit=importlib.util.module_from_spec(module);module.loader.exec_module(kit)
    edge=kit.EDGE
    n=448;count=21
    s=np.linspace(0,edge.x[-1],n,endpoint=False)
    rng=np.random.default_rng(312035)
    def band(sigma):
        x=gaussian_filter1d(rng.normal(size=n),sigma,mode='wrap');return x/x.std()
    outline=edge(s)*.001
    along=kit.unit(edge(s,1));radial=np.c_[along[:,1],-along[:,0]]
    # Sparse collapse along the toe spring and medial arch. The seat itself is
    # lower than the ground, so the interior and outside edges always disappear.
    spread=band(10.);tear=band(3.2);scree=band(1.02)
    press=np.clip(1.-kit.lift(outline[:,0]*1000.)/9.,0.,1.)
    # A heel compacts in patches. Interrupt the ridge at mixed spatial
    # scales; hard spots lose the entire lip, not just its last millimetre.
    fall=band(6.6)
    press*=np.clip(.57+.44*spread+.25*tear+.27*fall,0.,1.)
    ridge=(.0049+.00090*tear+.0004*scree)*press-.0024*(1.-press)
    width=.0040+.0013*np.tanh(spread)+.00076*np.tanh(tear)
    pivot=.0030+.0024*np.tanh(tear)+.0011*np.tanh(scree)
    offsets=np.linspace(-.009,.022,count)[:,None]+np.zeros((1,n))
    offsets[1:-1]+=.00033*rng.uniform(-1,1,size=(count-2,n))
    xy=outline[None]+radial[None]*offsets[:,:,None]
    xy[1:-1]+=along[None]*rng.uniform(-.00029,.00029,size=(count-2,n,1))
    slide=offsets-pivot
    wave=np.exp(-.5*(slide/(width*np.where(slide<0,.70,1.26)))**2)
    noise=.00032*rng.normal(size=(count,n))+.00029*scree[None]
    z=(ridge+.00085)*wave-.00085+noise
    z-=.010*np.clip((np.abs(offsets-.005)-.007)/.006,0.,1.)**2
    z=np.clip(z,-.012,.00665)
    z[[0,-1]]=-.012
    p=np.dstack([xy,z]);p=np.concatenate((p,p[:,:1]),axis=1).reshape(-1,3)
    triangles=grid(count,n+1)
    # Negative second UV1 distinguishes a small moving bank from a surveyed
    # ground vertex. It must recompute coast distance from absolute position.
    aux=np.tile([3.,-1.],(len(p),1))
    for key in ('SM_SoleBank','SM_SoleBankLeft'):
        print(key,encode(d/(key+'.bin'),p,triangles,uv=p[:,:2],uv1=aux))
        p[:,1]*=-1;triangles=triangles[:,[0,2,1]]


if __name__=='__main__':bank(Path(sys.argv[1]))
