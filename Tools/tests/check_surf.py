"""Reject coast geometry with under-sampled white water or broken wave fronts.
Measure actual source positions, not just the input interval list."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'SM_Sea.bin';_,n,t,_=np.fromfile(p,'<u4',4)
a=np.memmap(p,'<f4',mode='r',offset=16,shape=(n,18)); front=a[:,12]+a[:,13];q=a[(abs(a[:,0])<130)&(np.abs(front)<12)]
ex=np.unique(q[:,0]);samples=[np.sum(q[:,0]==x) for x in ex[::10]]
print('Reef: lateral step p99 / rows across 24 m crest',np.percentile(np.diff(ex),99),min(samples))
assert min(samples)>42 and np.percentile(np.diff(ex),99)<.6,'too sparse for breaking water on the reef'
assert a[:,1].min()<-5000 and q[:,1].max()<-140
