"""Reject attempts that exhausted graphics heaps during the actual walk.
The high water mark comes from a second process, not a graphics API budget estimate.
"""
from pathlib import Path
import sys,json,re,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());s=(p.parent/(p.name+'.log')).read_text(errors='replace');assert m['bench']==1
assert not re.search('Failed to allocate Device Memory|Out of memory on Vulkan|VK_ERROR_DEVICE_LOST|GPU Crashed|Device Removed|GPU timeout',s,re.I),'GPU allocation failed during run'
r=list(csv.DictReader((p/'route.csv').open()));a=np.array([[float(i[k]) for k in ('world','real_ms','yaw','pitch','x','y','z')]for i in r]);ms=a[1:,1];elapsed=a[:,0]-a[0,0]
assert abs(ms.sum()*.001-elapsed[-1])<.2
assert np.max(ms)<400. and (ms>100).sum()<8, 'persistent severe stutter'
if m['route']=='ramble' and elapsed[-1]>40.3:
    assert np.min(a[:,6])<-2 and np.max(a[:,6])>67 and np.ptp(a[:,2])>265 and np.min(a[:,3])<-76
    view=ms[elapsed[1:]<=42.];print('through 42s',len(view),'draws; FPS, ms P50,95,99,100:',np.round([1000./view.mean(),*np.percentile(view,[50,95,99,100])],2))
print('No in-flight allocation failures or clock clipping.')
