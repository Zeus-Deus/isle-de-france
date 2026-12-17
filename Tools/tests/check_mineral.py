"""Avoid sun-bleached ochre in a west-facing basalt formation; retain golden ledges.
The dark local colour and varied light must both be present in one actual game image."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='back' and m['w']==1920 and m['h']==1080
q=cv2.imread(str(p/'view_00000.png'))[234:421,897:1138,::-1].astype('f')
y=q@np.array([.213,.715,.072],dtype='f');x=np.percentile(y,[5,25,50,80,95]);low=q[y<x[1]].mean(0);hi=q[y>x[-2]].mean(0)
print('Tower Y P5,25,50,80,95:',x.round(2),'shadow and warm rock key RGB',low.round(1),hi.round(1))
assert 92<x[2]<159 and x[1]<123,'basalt remains pale ochre'
assert x[3]>149 and hi[0]-hi[2]>35 and hi[1]-hi[2]>12,'lost the warm light'
assert x[-1]<241 and x[0]>25,'unreadable crags'
