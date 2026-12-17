"""A lowland thicket should have a population of overlapping large crowns
as well as individual terminal sprays. Sample the geometric clumps themselves,
not noise in a top-down albedo or isolated pixel brightness.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'SM_BrabantCanopy.bin';_,n,t,_=map(int,np.fromfile(p,'<u4',4))
a=np.memmap(p,'<f4',mode='r',offset=16,shape=(n,18));tris=np.memmap(p,'<u4',mode='r',offset=16+72*n,shape=(t,3));assert t%20==0
ids=tris.reshape(-1,60);v=a[ids,:3];mid=v.mean(axis=1);w=np.ptp(v,axis=1);x,y,z=mid.T
apron=(abs(x)<530)&(y<890)&(z<140);root=apron&(np.arange(len(v))<21750);tips=apron&~root
assert np.sum(root)>12000 and np.sum(tips)>52000 and np.sum(tips)<96000
span=np.percentile(w[root,0],[10,50,90,99]);end=np.percentile(w[tips,0],[10,50,90,99]);wide=np.mean(w[root,0]>9.6);narrow=np.mean(w[root,0]<3.8);high=np.mean(w[root,2]>1.4*w[root,0]);leaf=a[ids[tips],15];cv=np.median(leaf.std(axis=1)/leaf.mean(axis=1))
print('Crown widths m / tip widths m p10/50/90/99; broad, narrow, tall, sub-crown contrast',span.round(3),end.round(3),np.round([wide,narrow,high,cv],4))
assert .156<wide<.43 and .13<narrow<.42 and .125<high<.45,'no broad overlapping stands between the taller trees'
assert 9.9<span[2]<16.2 and span[3]<22. and 1.64<end[1]<2.91 and end[3]<7.7,'lost fine terminal lobes or oversized crowns'
assert .135<cv<.248,'white and black confetti across each metre of foliage'
