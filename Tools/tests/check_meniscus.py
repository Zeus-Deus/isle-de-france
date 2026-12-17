"""At rest or in mid-stride a cuff and leg intersect the free surface.
An expanding ring from a past event does not substitute for displacement at a
present intersection. Measure the effect on the actual matched native views.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['w']==n['w']==1344 and m['frames']==n['frames'] and m['route']==n['route']=='wade'
assert m.get('immersed')==1 and n.get('immersed')==0,'missing current-foot water-displacement control'
assert m['ripples']==n['ripples'] and m['ripples']>4 and m['bore']==n['bore']==1
r,s=[list(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
feet,off=[list(csv.DictReader((d/'footing.csv').open()))for d in (p,q)]
assert len(r)==len(s) and len(feet)==len(off)==2*len(r)
result=[]
for j,(a,b) in enumerate(zip(r,s)):
    for key in 'eyex eyey eyez yaw pitch roll world sun steps'.split():assert a[key]==b[key]
    for k in (0,1):
        for key in 'x y z yaw lift swing'.split():assert feet[2*j+k][key]==off[2*j+k][key]
    A,B=[cv2.imread(str(d/f'view_{j:05d}.png'))for d in (p,q)]
    y=cv2.absdiff(A,B).max(2);boot=y[350:706,492:851];outer=np.r_[y[:170].ravel(),y[:,0:156].ravel(),y[:,1188:].ravel()]
    result.append([np.mean(boot>10),np.mean(outer>10),np.percentile(boot,99.5)])
a=np.array(result);print('Intersecting shoes, remote control and P99.5 / still effect',np.round(np.percentile(a,[10,50,90],axis=0),4),np.round(a[:6,0].mean(),5))
assert .016<np.median(a[:,0])<.52 and np.percentile(a[:,0],90)>.045 and a[:6,0].mean()>.0015,'no moving or resting waterline'
assert np.median(a[:,1])<.002 and np.median(a[:,2])>22,'too global or unreadable'
