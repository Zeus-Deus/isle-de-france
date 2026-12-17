"""Reject an opaque straight disc of foam around rocks: visible responses
should be local and vary during a complete passing wave. The same geometry
and glancing-angle camera are required in both draws."""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='basalt' and m.get('wash_rocks')==1 and n.get('wash_rocks')==0,'missing stone control'
assert m['w']==n['w'] and m['frames']==n['frames'] and m['frames']>=4*m['rate']
for src in (p,q):
 assert len(set((a['eyex'],a['eyey'],a['yaw']) for a in csv.DictReader((src/'route.csv').open())))==1
values=[]
for j in range(0,m['frames'],2):
 a,b=[cv2.imread(str(path/f'view_{j:05d}.png'),cv2.IMREAD_REDUCED_COLOR_2) for path in (p,q)];f=abs(a.astype('f')-b.astype('f')).mean(2);h,w=f.shape
 values.append([np.mean(f>14),np.mean(f>36.),np.mean(f[:h//6]>10.)])
s=np.array(values);print('Visible area p5 p50 p95 / peak',np.percentile(s,[5,50,95,100],axis=0).round(5));assert .002<np.percentile(s[:,0],95)<.20 and np.ptp(s[:,0])>.002 and np.median(s[:,2])<.009
