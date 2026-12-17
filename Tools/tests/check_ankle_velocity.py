"""Detect any genuinely non-flat gap in the new ankle interaction by
comparing controls, not by accepting a change in the level, terrain or lens.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1344 and m['frames']==n['frames'] and m['route']==n['route']=='wade'
assert m.get('immersed')==1 and n.get('immersed')==0
assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
rows=list(csv.DictReader((p/'route.csv').open()));legs=list(csv.DictReader((p/'footing.csv').open()));effects=[]
for i in range(len(rows)):
    a,b=[cv2.imread(str(path/f'view_{i:05d}.png')) for path in (p,q)]
    dy=(a.astype('f')-b)@np.float32([.072,.715,.213]);near=dy[356:700,496:860];amount=np.mean(abs(near)>9.)
    speed=0. if i==0 else max(np.linalg.norm([float(legs[2*i+k][c])-float(legs[2*i+k-2][c])for c in ('x','y')])for k in (0,1))*m['rate']/100.
    effects.append([speed,amount,np.mean(near>15),np.mean(near<-9)])
A=np.array(effects);still=A[A[:,0]<.13];move=A[A[:,0]>1.8]
print('Median response at rest / in motion, bright and dark sides of ripple',np.round([np.median(x,0)for x in(still,move)],5))
assert len(still)>9 and len(move)>50 and np.median(move[:,1])>1.2*np.median(still[:,1]),'foam sticking to legs'
assert np.mean(move[:,2])>.002 and np.mean(move[:,3])>.001,'only a painted contour'
