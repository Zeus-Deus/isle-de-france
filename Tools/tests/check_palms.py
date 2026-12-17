"""A check on silhouette and leaf counts before adding leaning coconut trees."""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])
for i in range(3):
    for k in ['Fronds','Palmwood']:
        f=p/f'SM_{k}{i}.bin';assert f.is_file(),f.name
        _,n,t,_=np.fromfile(f,'<u4',4)
        q=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
        assert 6<q[:,2].max()<24 and np.isfinite(q).all()
        if k=='Fronds':assert 5<np.ptp(q[:,0])<14 and 10000<t<130000
        else: assert q[:,2].min()<0 and 900<t<40000
        print(k,i,n,t,'height',float(q[:,2].max()))
