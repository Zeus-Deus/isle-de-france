"""The beach photographs show low, sparse foreground runners but layers of
mature foliage behind the palms. Bound rear openings and avoid swapping a
naked background for a straight hedge. This is a geometric proxy, not a
pixel-coverage measurement of the actual masked leaves.
"""
from pathlib import Path
import sys, json, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast

p=Path(sys.argv[1]); samples=[]
for m in json.loads((p/'placement.json').read_text())['stands']:
    if m['cull']!=15500 or not m['mesh'].startswith(('SM_Bush','SM_Scrub')): continue
    path=p/(m['mesh']+'.bin'); _,n,nt,_=np.fromfile(path,'<u4',4)
    v=np.memmap(path,dtype='<f4',mode='r',offset=16,shape=(n,18))
    dx,dy,dz=np.ptp(v[:,:3],axis=0);q=np.array(m['poses'])
    x,y=q[:,:2].T*.01; width=dx*q[:,6]*.67+dy*q[:,7]*.33
    samples.extend(np.c_[x,y-coast(x),width,dz*q[:,8],nt*np.ones_like(x)])

x,bar,w,h,cost=np.array(samples).T
rear=(bar>=18.)&(bar<=32.)
axis=np.arange(-19.,19.,.25)
# Project an inscribed ellipsoid, then count overlapping live centres
# independently of the shadow/light applied to a leaf.
mask=np.maximum(0.,1.-((axis[:,None]-x[None,:])/(.40*w[None,:]))**2)
layers=np.sum((mask>.01)*rear*(h>.85),axis=1)
roof=np.max(mask**.37*rear*h,axis=1)
metrics=np.array([(layers==0).mean(),(layers>=2).mean(),(layers>=3).mean(),np.median(roof),(roof>1.3).mean(),(roof>3.).mean()])
print('Rear voids / two / three layers, median roof, shoulder-high and >3m',metrics.round(3))
assert metrics[0]<.061 and metrics[1]>.77 and metrics[4]>.867,'bare slots behind the palm belt'
assert .49<metrics[2]<.87 and .137<metrics[5]<.63 and 1.94<metrics[3]<3.2,'even hedge or no crowns'
assert cost.sum()<5_100_000,'too many simultaneous whole scans'
assert not ((abs(x)<2.5)&(bar<18.)&(h>.52)).any(),'closed the walking lane'
