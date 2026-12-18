"""A visible change of evidence, not just a successful exposure flag.
Compare the same world pose immediately before both shutter requests.
"""
from pathlib import Path
import sys,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'route.csv').open()));shots=[i+1 for i,(w,r) in enumerate(zip(q,q[1:]))if r['key']=='E'and w['key']=='Idle']
a,b=shots[1:];assert abs(float(q[a-1]['yaw'])-float(q[b-1]['yaw']))<.1
def patch(t):
 rgb=np.asarray(Image.open(p/('view_%05d.png'%t)).convert('RGB').resize((1600,900))).astype(float)
 return rgb[390:510,622:978]
low,high=[np.median([patch(j) for j in range(t-6,t)],axis=0)for t in (a,b)]
d=(low-high).mean(-1);line=d[51:69,123:233];fish=(line>18.)
print('Centre change 50/90/98',np.round(np.percentile(line,[50,90,98]),1),'coherent pixels',fish.sum(), 'columns',np.count_nonzero(fish.sum(0)>=3),'width',np.ptp(np.where(fish)[1])if fish.any()else 0)
assert fish.sum()>625 and np.count_nonzero(fish.sum(0)>=3)>78,'no sustained dark opening'
assert np.percentile(line,90)>28. and np.median(high[51:69,132:218])<174.,'reflection hides pass'
assert abs(np.median(d[6:30]))<12 and abs(np.median(d[-30:-6]))<12,'global exposure change'
for j in range(a-2,b,5):
 assert int(q[j]['pending'])==0 and 10400.<abs(float(q[j]['x']))<17000.
