"""The contacts are portable, paired to the pitch elevations in the actual game file."""
from pathlib import Path
import sys,struct,numpy as np
p=Path(sys.argv[1]);source=Path(sys.argv[2]);f=p/'Notches.rock'
assert f.is_file(),'player cannot resolve the grips'
r=f.read_bytes();tag,n=struct.unpack_from('<II',r);assert tag==0x31434d4c and n==3;i=8
route=(source/'Spur.trail').read_bytes();size,=struct.unpack_from('<I',route,4);q=np.frombuffer(route,dtype='<f4',count=size*3,offset=24).reshape(-1,3)
for j in range(n):
    a,b=struct.unpack_from('<2I',route,24+12*size+8*j);rows,w,h,s=struct.unpack_from('<Ifff',r,i);i+=16
    assert 20<=rows<80 and abs(np.linalg.norm(q[b,:2]-q[a,:2])-w)<.04 and abs(q[b,2]-q[a,2]-h)<.04
    v=np.frombuffer(r,dtype='<f4',count=rows*6,offset=i).reshape(rows,6);i+=rows*24
    assert abs(s-.296)<1.e-5 and abs(v[-1,2]-h)<.01
    for k in (0,3):
        assert np.isfinite(v).all() and np.min(np.diff(v[:,k+2]))>10 and np.max(np.diff(v[:,k+2]))<30.4
        assert np.all(v[::2,k+1]<-8) and np.all(v[1::2,k+1]>8)
    print(rows,'steps over',round(h,2),'cm')
assert i==len(r)
