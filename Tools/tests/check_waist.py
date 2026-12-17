"""Check the downward-sightline blind spot, after stance settles and before crouch.
Use fixed input, not a crop hidden by a change in pitch. This is photometric only."""
from pathlib import Path
import sys,json,cv2,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='input' and m['rate']==30
fractions=[];places=[]
for i in range(140,151):
    z=r[i];assert float(z['pitch'])<-78 and float(z['height'])>155
    im=cv2.imread(str(p/f'view_{i:05d}.png'),0); h,w=im.shape
    part=im[int(.7*h):,round(.23*w):round(.77*w)]
    fractions.append(float(np.mean(part<24))); places.append(np.percentile(part,[1,5,50,95]))
print('Dark twin patches at full down and Y percentiles:',np.round(fractions,3),np.round(np.mean(places,0),2))
assert max(fractions)<.09 and np.percentile(places,50,axis=0)[1]>23, 'camera sees the black waist cavities'
assert np.mean(places,axis=0)[3]-np.mean(places,axis=0)[2]>21, 'cloth washed out'
