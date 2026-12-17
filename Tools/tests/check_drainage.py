"""A per-frame retained wetting signal: sample the same independent volcanic
ledge, near-water sun and reverse pair. Never accept a global exposure shift."""
from pathlib import Path
import sys, json, cv2, numpy as np
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route']=='wash' and m['frames']==n['frames'] and m['frames']>=4*m['rate']
assert m.get('wet_memory')==1 and n.get('wet_memory')==0,'no wet-film control'
changes=[];upper=[];shapes=[]
for j in range(len(list(p.glob('view_*.png')))):
 x,y=[cv2.imread(str(path/f'view_{j:05d}.png')) for path in (p,q)];h,w=x.shape[:2];delta=cv2.absdiff(x,y).mean(2);changes.append(np.mean(delta[round(.39*h):,:]>9));upper.append(np.mean(delta[:round(.15*h),:]>9));shapes.append(cv2.resize(delta,(160,90)))
print('retreat pixels and away (p10,50,90)',np.percentile(changes,[10,50,90]).round(4),np.percentile(upper,[10,50,90]).round(4))
assert max(changes)>.04 and np.std(changes)>.009 and np.median(upper)<.003,'wetting and drying must be local and vary'
assert np.mean(np.stack(shapes).std(0)>5)>.02
