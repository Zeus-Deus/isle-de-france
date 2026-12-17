"""A visible response to the real shoe contact should propagate all the way
through the wake instead of disappearing on the next step."""
from pathlib import Path
import sys, json, cv2, numpy as np, csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='wade' and m['frames']==n['frames'] and m['frames']>120,'no look-down water walk'
assert m['ripples']>=5 and n['ripples']==0 and m['prints']==n['prints']==0
r=list(csv.DictReader((p/'route.csv').open()));mask=np.array([float(i['z'])<0 for i in r]);assert mask.all()
counts=[];upper=[]
for j in range(len(r)):
 x,y=[cv2.imread(str(path/f'view_{j:05d}.png')) for path in (p,q)];h,w=x.shape[:2];delta=cv2.absdiff(x,y).max(2)
 counts.append(float((delta[round(h*.29):round(h*.96),round(w*.15):round(w*.85)]>12).mean()));upper.append(float((delta[:round(h*.16)]>12).mean()))
print('wake: median/P90/max pixel share in shoe region',np.round(np.percentile(counts,[50,90,100]),5),'distant',np.round(np.percentile(upper,[50,90]),5))
assert max(counts[:4])<.001 and np.percentile(counts,90)>.012 and np.median(counts)>.003 and np.median(upper)<.003,'moving water lacks localized shoe wakes'
