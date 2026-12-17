"""Finite-volume shoreline forcing used to qualify the advecting crest mesh.
Evaluate the actual generated transfer field and its derivatives, not a second
hand-written wave function."""
from pathlib import Path
import sys,numpy as np, json
p=Path(sys.argv[1]);assert (p/'swash-profile.npz').exists(),'missing runup table'
with np.load(p/'swash-profile.npz') as data:
    x,t,h,v,foam,bed=[data[k]for k in ('x','t','surface','speed','foam','bed')]
assert np.all(np.isfinite(h)) and np.all(np.isfinite(v)) and h.shape==v.shape==foam.shape==(len(t),len(x))
assert len(t)>=384 and len(x)>=512 and np.ptp(t)>15 and np.ptp(x)>11
wet=h>bed+.002;edge=np.max(np.where(wet,x,-40.),axis=1);assert edge.min()>-1.6 and edge.max()<1.74 and np.ptp(edge)>.72
assert np.abs(edge[0]-edge[-1])<.15 and np.abs(np.diff(edge)).max()<.34
assert (h>=bed-.24).all() and np.nanmax(abs(v))<3.2 and 0<=foam.min()<foam.max()<=1
shore=(x>-.92)&(x<.041);shoal=(x>-4.3)&(x<-2.9)
assert np.mean(np.abs(np.diff(h[:,shoal],axis=0)))>1e-4
assert np.mean(foam[:,shore]>.1)>.075 and np.mean(foam[:,shore]>.68)<.49 and np.mean(foam[:,shoal])<.32
assert np.max(abs(h[0]-h[-1]))<.028 and np.mean(abs(h[0]-h[-1]))<.004
print('Runup span (m), elevation (m), stream speed (m/s), foam fraction',np.round([edge.min(),edge.max(),h[:,shoal].max(),abs(v).max(),np.mean(foam[:,shore]>.1)],4))
