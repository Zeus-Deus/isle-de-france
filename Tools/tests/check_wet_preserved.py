"""Check that new airborne sand cannot affect the hydraulic solve or move
any intertidal feature. Wet-side records are not allowed approximate equality.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
import flume
p,q=map(Path,sys.argv[1:]);a,b=flume.chart(p),flume.chart(q)
for i,j in zip(a,b):
 assert np.array_equal(i,j),(i.shape,abs(i-j).max())
print('All',a[-1].size,'hydraulic bed values identical including solver borders')
for pat in ['SM_Beach.bin','SM_Contact.bin']:
 f,g=[d/pat for d in (p,q)];_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));assert f.stat().st_size==g.stat().st_size
 x,y=[np.memmap(path,'<f4',mode='r',offset=16,shape=(nv,18))for path in (f,g)]
 assert np.array_equal(x[:,:2],y[:,:2]) and np.array_equal(x[:,10:],y[:,10:])
 mask=(x[:,1]<4.1)|(x[:,12]<2.46)
 assert np.array_equal(x[mask,2],y[mask,2]);print(pat,'preserved wet vertices / physically changed',mask.sum(),(x[:,2]!=y[:,2]).sum())
