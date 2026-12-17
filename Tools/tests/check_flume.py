"""Finite-volume 2D solver gate: no lateral transport in an invariant tank,
preserve a still pool (including dry terrace), then scatter an oblique wave off an
asymmetric obstacle. All coordinates here are metres; no Unreal viewer required.
"""
from pathlib import Path
import sys,numpy as np
here=Path(__file__).resolve().parents[1]/'coast';sys.path.insert(0,str(here))
assert (here/'flume.py').is_file(),'the existing wave table has only one horizontal coordinate'
import flume
x,y=np.meshgrid(np.arange(128)*.0625,np.arange(84)*.0625);bed=.079*(y-3.5)+.011*np.cos(4.5*x-1.6*y)
head=bed+.47*np.exp(-((x-3.27)/.56)**2-((y-1.97)/.42)**2)
def trial(top,bump):
    z=np.ascontiguousarray(top,dtype='f8');h=np.maximum(-z,0)+bump;u=np.zeros_like(z);v=u.copy();q=np.stack((h,u,v));scratch=np.zeros_like(q);ocean=np.zeros((3,z.shape[1]));mass=h.sum();family=[]
    for i in range(430):
        flume.advance(z,q,scratch,.00625,.0625,ocean,True);q,scratch=scratch,q
        if i%10==0:
            h,u,v=q;assert np.isfinite(q).all() and h.min()>-1.e-10 and abs(h.sum()/mass-1.)<2.e-8
            wet=h>.001;family.append([abs(h-np.maximum(-z,0.)).max(),abs(u[wet]).max(),abs(v[wet]).max()])
    return np.max(family,axis=0),q
at_rest,_=trial(head,0.);pulse=.043*np.exp(-((y-.83)/.18)**2)
uniform,_=trial(.079*(y-3.5),pulse);diffracted,q=trial(head,pulse)
print('Peak elevation change, x/y speed in lake, uniform pulse, obstacle (m, m/s)',np.round([at_rest,uniform,diffracted],7))
assert max(at_rest)<1e-8 and uniform[1]<1e-8 and uniform[2]>.036
assert .053<diffracted[1]<2.84 and np.mean(np.abs(q[1,10:40,29:80]))>.001,'no lateral diffraction behind the rock'
