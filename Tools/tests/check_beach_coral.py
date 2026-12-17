"""The beach specimen is an eroded fragment, not a whole, regularly pitted dome.
Measure the fabricated calices in the source, not a contrast adjustment to the photo.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1])/'SM_WrackColony4.npz'
with np.load(p)as a:pts,n,t,c=[a[k]for k in ('p','n','t','c')]
links=t.ravel();other=np.roll(t,1,1).ravel();rise=np.einsum('ij,ij->i',pts[other]-pts[links],n[links]);core=np.flatnonzero(np.bincount(links,minlength=len(pts))>=8)
height=np.bincount(links,weights=rise,minlength=len(pts))[core]/np.bincount(links,minlength=len(pts))[core];mask=(n[core,2]>.2)&(height>.00015);low,med,high=np.percentile(height[mask]*1000,[20,50,80]);chroma=c[core[mask],0];q=np.ptp(pts,axis=0);flank=q[2]/max(q[:2]);print('Surviving upward pits, depth in mm, red p90/p10, aspect',mask.sum(),np.round([low,med,high,np.percentile(chroma,90)/np.percentile(chroma,10),flank],3))
assert .32<flank<.56 and .56<q[1]/q[0]<.805, 'round, mechanically whole dome'
assert high/low>2.04 and .60<med<1.78 and .3<low and mask.sum()>172,'too regular or collapsed skeletal cups'
assert np.percentile(chroma,90)/np.percentile(chroma,10)>1.94,'missing filled and open cells'
