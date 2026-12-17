"""A gap of collapsed sand at the toe and heel is more credible than a
continuous extruded ring. Check extent, not the random seed or angle.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])
for m in ('SM_SoleBank','SM_SoleBankLeft'):
    f=p/(m+'.bin');_,n,t,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));profile=a[:,2].reshape(21,-1)[:,:-1].max(0)
    gap=(profile<.0003);ridge=(profile>.0038);high=profile>.005
    print('Gaps / readable hummocks / high clumps, median in mm',np.round([gap.mean(),ridge.mean(),high.mean(),1000*np.median(profile)],4))
    assert .335<gap.mean()<.61 and .088<ridge.mean()<.41 and .021<high.mean()<.21,'a heavy continuous sole crust'
    assert np.mean(np.diff(gap)!=0)<.23,'sparkling single-grain noise, not clusters'
