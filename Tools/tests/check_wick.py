"""A shoes-only material comparison. Keep the world, camera, leg and
water-contact geometry invariant. Show an actual absorbed band on the lifted
cloth, rather than a global dimming of the view as we enter the water.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1344 and m['frames']==n['frames'] and m['route']==n['route']=='wade'
assert m.get('wicking')==1 and n.get('wicking')==0 and m.get('immersed')==n.get('immersed')==1,'no garment control'
assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
r,s=[list(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
result=[]
for j,(a,b) in enumerate(zip(r,s)):
    for key in 'eyex eyey eyez yaw pitch roll world sun steps'.split():assert a[key]==b[key]
    A,B=[cv2.imread(str(d/f'view_{j:05d}.png'))for d in(p,q)]
    dy=(A.astype('f')-B)@np.float32([.072,.715,.213]);near=dy[356:702,494:850];outer=dy[:253]
    result.append([np.mean(near<-9),np.mean(near>9),np.mean(abs(outer)>9),np.percentile(near,1)])
a=np.array(result);print('Dark and light shares / distant / darkest percentile',np.round(np.percentile(a,[10,50,90],axis=0),5))
assert np.percentile(a[:,0],90)>.012 and np.median(a[:,2])<.001 and np.percentile(a[:,3],10)<-16,'no retained wet band'
