"""Clump witness from a fixed near root view, not a crop-specific material.
Compare the same pre-and post views. Ignore small changes in temporal reconstruction.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
base,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (base,q)]
assert m['route']==n['route'] in ('back','floor','roots','custom','shade','reverse') and m['w']==n['w']==1920 and m['working_hdr'] and n['working_hdr']
for d in (base,q):
    z=next(csv.DictReader((d/'route.csv').open()));pose=tuple(z[k] for k in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'))
    if d==base:fixed=pose
    else:assert pose==fixed
x,y=[cv2.imread(str(p/'view_00000.png')).astype('f')[:,:,::-1]for p in (base,q)]
a=abs(x-y).mean(2);use=a>17;green=(y[:,:,1]>y[:,:,0]+4)&(y[:,:,1]>y[:,:,2]+10)
h,w=use.shape
print('Occupancy / change x green / losses / large / top edge',np.round([use.mean(),(use&green).mean(),((a>18)&(y.max(2)<6)).mean(),(a>42).mean(),use[:h//5].mean()],5))
assert n['instances']>m['instances'] and .001<use.mean()<.4,'unpopulated or blanket'
assert np.mean(use&green)>.00028 and ((a>18)&(y.max(2)<6)).mean()<.003,'no leaf response or solid black patch'
if n['route']=='back':assert use[:h//5].mean()<.002 and use.mean()<.09,'hid the mountain'
