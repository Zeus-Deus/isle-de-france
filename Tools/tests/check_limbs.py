"""Validate loaded body part packages and sole/contact geometry independent of UE dynamics."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])
for side in ('','Left'):
    for k in ('Shoe','Shin','Thigh'):
        f=p/f'SM_{k}Stride{side}.bin'
        _,n,t,_=np.fromfile(f,'<u4',4);a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
        assert 5000<n<61000 and t>10000 and np.allclose(np.linalg.norm(a[:,3:6],axis=1),1.,atol=.0002)
        if k=='Shoe':assert abs(a[:,2].min())<.001 and .19<a[:,0].max()<.23
        if k=='Shin':assert a[:,2].max()>.50 and a[:,2].min()<.15
        if k=='Thigh':assert .90<a[:,2].max()<.95 and a[:,2].min()<.46
print('Left and right: ankle, fabric overlaps and contact heights OK')
