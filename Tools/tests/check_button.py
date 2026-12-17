"""Require a three-dimensional placket with real thread and shell buttons.
Check the actual garment, not a crop. Keep UV flow consistent and the fabric
closed around the waist. No hardware floating free above its attachment.
"""
from pathlib import Path
import sys,numpy as np
from scipy.spatial import cKDTree
p=Path(sys.argv[1]);f=p/'SM_Shirt.bin';_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18));xy=v[:,:3];sel=v[:,12];print('Upper body markers by vertices',nv,nt,'max marker',max(sel));assert max(sel)>2.95,'no tailored linen'
cloth=xy[sel==1.];strip=xy[sel==2.];button=xy[sel==3.];sew=xy[sel==4.];print('Outer front, placket, shell, seam stitches',len(cloth),len(strip),len(button),len(sew))
assert len(cloth)>10050 and len(strip)>2000 and len(button)>900 and len(sew)>3000
net=cKDTree(strip);dist=net.query(button)[0];print('Button stand-off, mm + y extent',np.round(np.percentile(dist*1000,[1,50,91,100]),3),np.ptp(button[:,1]));assert dist.max()<.008 and np.max(np.abs(button[:,1]))<.038
z=button[:,2];g=np.diff(np.sort(z));assert 2<=np.count_nonzero(g>.032)<=4,'missing shell snaps'
assert np.ptp(strip[:,1])<.063 and np.ptp(strip[:,2])>.247
assert np.isfinite(v).all() and np.max(abs(v[:,14:]))<=1. and np.min(np.linalg.norm(v[:,3:6],axis=1))>.998
