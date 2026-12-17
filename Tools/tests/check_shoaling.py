"""Capture the held exposure, crests and leeward shoreline under the selected light.
Compare the remote sea as well as local effects: no cut or changed sky plate."""
from pathlib import Path
import sys, cv2, numpy as np, json, csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route'] and m['w']==n['w'] and m['h']==n['h']
assert m.get('bore')==1 and n.get('bore')==0,'no physics vs basic ocean control'
r=[];a=[]
for j in range(m['frames']):
 rgb=[cv2.imread(str(path/f'view_{j:05d}.png')) for path in (p,q)]; h,w=rgb[0].shape[:2]
 diff=cv2.absdiff(*rgb).max(2);r.append(np.mean(diff[int(.49*h):int(.89*h),:]>13));a.append(np.mean(diff[:int(.19*h),:]>13))
print('Disturbed top vs foreground area',np.round(np.percentile(a,[10,50,90]),3),np.round(np.percentile(r,[10,50,90]),3))
assert np.median(r)>.04 and np.median(a)<.03,'no visible effect in surf or nonlocal change'
