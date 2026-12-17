"""A low sun should reveal just a little negative space to either side
of the body. Projected gaps, inside two fixed rows of the accepted stance.
"""
from pathlib import Path
import sys,json,csv,cv2,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());a=next(csv.DictReader((p/'route.csv').open()))
assert m['w']==1920 and m['route']=='custom' and abs(float(a['yaw'])-95.)<.1 and float(a['sun'])==14.
assert abs(float(a['x'])-16.)<.1 and abs(float(a['y'])-98.)<.1 and abs(float(a['pitch'])+25)<.2
g=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_GRAYSCALE);r=cv2.GaussianBlur(g,(0,0),1.2)
q=[]
for j in range(609,677):
    s=r[j,688:973]<168;u=np.flatnonzero(np.diff(np.r_[False,s,False]));v=[(688+a,688+b)for a,b in u.reshape(-1,2)if b-a>6]
    lo,hi=next((x for x in v if x[0]<818<x[1]),(0,0));assert lo>690 and hi<971 and hi-lo>95
    left=min([lo-h for l,h in v if h<lo]+[999]);right=min([l-hi for l,h in v if l>hi]+[999]);q.append([left if left<80 else 0,right if right<80 else 0])
gap=np.asarray(q);print('Visible row fraction and median air between wrist and torso px',np.round(np.mean(gap>1,axis=0),3),np.median(gap,axis=0))
assert np.min(np.mean(gap>1,axis=0))>.41 and np.mean(gap[:,1])<24. and np.median(gap[:,0])<18.,'a wrist hidden or stiff arm'
