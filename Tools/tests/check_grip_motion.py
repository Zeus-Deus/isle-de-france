"""Compare a moving grip, rigid control and same-draw glove-free eye at 6 Hz.
No camera realignment. Require evidence in both hands and near-identical
background. This is native motion over the same walking state, not optical flow.
"""
from pathlib import Path
import sys,json,cv2,csv,numpy as np
cv2.setNumThreads(1)

def take(p):
 m=json.loads((p/'take.json').read_text());rr=list(csv.DictReader((p/'route.csv').open()))
 assert m['route']=='feet' and m['frames']==len(rr) and m['w']>=1600 and m['frames']>=82 and m['rt_lumen_active']
 return m,[[r[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin sky_scale'.split()]for r in rr]

p,q,r=map(Path,sys.argv[1:]);(a,f),(b,g),(c,h)=map(take,(p,q,r));assert f==g==h
assert a['visible_arms']==b['visible_arms']==1 and c['visible_arms']==0
assert all(a[k]==b[k]==c[k] for k in 'w h rate warm live_sky study screen'.split())

def frame(root,i):
 return cv2.imread(str(root/f'view_{i:05d}.png'))
rows=[]
for j in range(0,len(f),a['rate']//6):
 old,new,bg=[frame(d,j)for d in(p,q,r)]
 def mask(x):return cv2.absdiff(x,bg).max(2)>42
 diff=cv2.absdiff(new,old).max(2);m=mask(old);n=mask(new);rows2=[]
 for b0,b1 in ((.086,.406),(.59,.93)):
  area=np.s_[int(.565*a['h']):int(.927*a['h']),int(b0*a['w']):int(b1*a['w'])]
  u,v=m[area],n[area];d=diff[area];rows2.extend([np.sum((u^v)&(d>39))/max(1,np.sum(u|v)),np.sum((u|v)&(d>39)),np.mean(v)])
 rows.append(rows2+[np.median(diff[:a['h']//3]),np.mean(diff[:a['h']//3]>34)])
values=np.array(rows);print('Moving vs rigid, L and R, fraction of union shifted / modified pixels / arm cover, background',np.percentile(values,[10,50,90],axis=0).round(5));assert np.median(values[:,6])<3 and np.median(values[:,7])<.001,'not a matched beach'
assert np.min(np.percentile(values[:,[0,3]],78,axis=0))>.017 and np.min(np.std(values[:,[0,3]],axis=0))>.006,'no moving fingers'
assert np.min(np.median(values[:,[1,4]],axis=0))>210 and np.max(values[:,[2,5]])<.39,'no local motion, or occluded the beach'
