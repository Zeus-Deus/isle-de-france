"""Moving breaker energy must not come from a line in screen space.
Check the physical west shelf changes in the actual game: compare an
unrelated sky, reef, and berm over the same moving tide and shallow water.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='line' and m['frames']==n['frames']==138
poses=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(i[k]==j[k]for i,j in zip(*poses) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
v=[];mask=[]
for j in range(0,m['frames'],3):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png')).astype('f') for path in(p,q)];dl=(t-c)@np.float32([.072,.715,.213]);surf=dl[533:553,232:1181];w=np.abs(surf)>22;mask.append(w)
 v.append([np.mean(w),np.mean(surf>22),np.mean(surf<-22),np.median(abs(dl[56:286,232:1181])),np.median(abs(dl[759:1047,202:1524]))])
u=np.median(v,axis=0);print('Moving crest, brighter and darker, sky and berm control, changed start / end',np.round(u,4),np.mean(mask[0]!=mask[-1]));assert .008<u[0]<.26 and min(u[1:3])>.0015 and np.mean(mask[0]!=mask[-1])>.014,'same painted shelf or a brightened seam'
assert max(u[-2:])<1.6,'sky/near changed'
