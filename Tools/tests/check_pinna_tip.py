"""Measure aerial hand-made pinnae on the saved tree, not fan count. The
outer fifth must become progressively narrower and wind-worn, with an
asymmetric broken edge; a row of identical triangular chops is not a fringe.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);
for j in range(3):
 f=p/f'SM_Fronds{j}.bin';_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18));uv=a[:,10:12];mask=uv[:,0]==0
 ids=np.flatnonzero(mask&(uv[:,1]==0));good=ids[ids+2<nv];idx=good[(uv[good+1,1]==.5)&(uv[good+2,1]==1)&(uv[good+1,0]==0.)]
 assert 1200<len(idx)<4600
 patch=a[idx[:,None]+np.arange(21)].reshape(-1,7,3,18);w=np.linalg.norm(patch[:,:,0,:3]-patch[:,:,2,:3],axis=2);ratio=w[:,5]/w[:,2];d=patch[:,4,:,:3].mean(axis=1)-patch[:,1,:,:3].mean(axis=1);d=d/np.linalg.norm(d,axis=1)[:,None]
 asym=abs(np.sum((patch[:,-1,0,:3]-patch[:,-1,2,:3])*d,axis=1));taper=w[:,4]/w[:,2]
 print(j,'pre-tip width ratio, P10/50/90, inner taper, P90 tip asymmetry mm',np.round([*np.percentile(ratio,[10,50,90]),np.median(taper),np.percentile(asym,90)*1000],3))
 assert .28<np.median(ratio)<.53 and np.ptp(np.percentile(ratio,[10,90]))>.101 and np.median(taper)<.79,'same abrupt paddle tip across the whole frond'
 assert .004<np.percentile(asym,90)<.018 and np.percentile(asym,10)<.0026
 assert np.mean(w[:,-1]<w[:,-2])>.956,'fold exceeds leaf width'
