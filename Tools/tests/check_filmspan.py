"""A visible wet band should lag a receding wave, rather than a constant dark
stamp on the ground. Measure the effect behind the actual edge separately
from the pure specular white on water and on exposed sand. Compare at the
same time, same head and in the same game."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q,r=map(Path,sys.argv[1:]);m,n,e=[json.loads((x/'take.json').read_text()) for x in (p,q,r)]
assert m['route']==n['route']==e['route']=='wash' and m['frames']==n['frames']==e['frames'] and m['frames']>=4*m['rate']
assert m['wet_memory']==1 and n['wet_memory']==0 and m['bore']==1
paths=[list(csv.DictReader((s/'route.csv').open())) for s in (p,q,r)];assert all([a[k] for a in paths[0]]==[a[k] for a in s] for s in paths[1:] for k in ('world','sun','eyex','eyey','eyez','pitch','yaw','roll'))
A=[];E=[]
for j in range(0,m['frames'],2):
 f=[cv2.imread(str(t/f'view_{j:05d}.png'),cv2.IMREAD_REDUCED_COLOR_2).astype('f') for t in (p,q,r)]
 a,b,c=f;h,w=a.shape[:2];delta=(a-b).mean(2);mask=abs(a-c).mean(2)<16.
 region=np.s_[int(.38*h):,int(.62*w):int(.93*w)]
 A.append([np.mean((delta[region]<-12.)&mask[region]),np.mean((delta[region]>12.)&mask[region])]);E.append(np.mean((abs(delta)<6.)[:int(.18*h)]))
A=np.array(A);print('Visible exposed dark film / reflective film fractions, p10,50,90,max:',np.percentile(A,[10,50,90,100],axis=0).round(4),'unaffected water',np.median(E))
assert np.max(A[:,0])>.033 and np.std(A[:,0])>.012 and np.median(E)>.99,'no discernible temporary drenched band on exposed sand'
