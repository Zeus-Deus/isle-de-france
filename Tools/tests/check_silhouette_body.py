"""A human shadow must not have a pointed glove or the same rigid shoulder
and wrist at all times. Qualify silhouettes from the exported hand, forearm and
head sets; game-pose and motion checks follow separately.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])
def parts(name):
    path=p/('SM_Shadow'+name+'.bin');_,n,t,_=map(int,np.fromfile(path,'<u4',4));a=np.memmap(path,dtype='<f4',mode='r',offset=16,shape=(n,18));tri=np.memmap(path,dtype='<u4',mode='r',offset=16+n*72,shape=(t,3));assert tri.max()<n and np.isfinite(a).all();return a[:,:3].astype(float)
arm=parts('Arm');bust=parts('Bust');x,y,z=arm.T
wrist=(abs(z+.515)<.012);elbow=abs(z+.293)<.021;tip=z<-.672;head=bust[(bust[:,2]>.635)&(bust[:,2]<.9)]
print('Arm length / wrist, elbow centres / breadth of hand / head',round(np.ptp(z),3),np.mean(arm[wrist],0).round(3),np.mean(arm[elbow],0).round(3),np.round(np.ptp(arm[tip],0),3),np.round(np.ptp(head,0),3))
assert .732<np.ptp(z)<.845 and len(x)>3600 and tip.sum()>470 and np.ptp(x[tip])>.061 and np.ptp(y[tip])>.028,'ends in a single tapered mitten'
assert np.mean(x[wrist])-np.mean(x[elbow])>.084,'stiff elbow'
assert .18<np.ptp(head[:,1])<.235 and .202<np.ptp(head[:,0])<.288 and len(head)>1200,'simple sphere instead of contoured head'
