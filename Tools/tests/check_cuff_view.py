"""Two matched downward views with and without visible cuff surfaces.
Same physical arms cast shadows in both. Keep changes away from the
focal target and confirm visible life in the lower part of the frame.
"""
from pathlib import Path
import sys,json,csv,cv2,numpy as np
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((a/'take.json').read_text()) for a in (p,q)]
assert m.get('visible_arms')==1 and n.get('visible_arms')==0,'missing paired visible arm control'
assert m['map']==n['map']=='WestShore' and m['w']==n['w'] and m['h']==n['h'] and m['frames']==n['frames'] and m['route']==n['route']
r,s=[list(csv.DictReader((a/'route.csv').open())) for a in(p,q)]
assert all(x[k]==y[k]for x,y in zip(r,s,strict=True)for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split())
rows=[]
for j in range(0,len(r),max(1,m['rate']//6)):
 a,b=[cv2.imread(str(path/f'view_{j:05d}.png'))for path in(p,q)];h,w=a.shape[:2];delta=cv2.absdiff(a,b).max(2);mask=delta>38
 lo=mask[round(.48*h):];target=mask[round(.32*h):round(.55*h),round(.43*w):round(.57*w)]
 rows.append([float(r[j]['pitch']),mask.mean(),lo[:,:w//2].mean(),lo[:,w//2:].mean(),target.mean(),mask[:h//5].mean()])
a=np.array(rows);print('Visible arms: pitch, total, left, right, central, top',np.percentile(a,[10,50,90,100],axis=0).round(5))
assert np.max(a[:,1])<.16 and np.max(a[:,4])<.06 and np.median(a[:,5])<.004,'occluded ground, face or horizon'
if m['route']=='feet':assert np.min(a[:,2:4])>.0015 and a[0,1]>.005,'no visible hands on both sides at rest'
if m['route']=='inspect':assert np.max(a[:,1])>.0025 and np.median(a[:,1])<.065,'hands do not enter the lower corners naturally'
