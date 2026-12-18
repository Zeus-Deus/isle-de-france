"""The second sight must show blue water through the sand, not rust-red flare.
Keep the same pose, sample a hold, never the shutter curtain or a single flash.
"""
from pathlib import Path
import sys,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'route.csv').open()));s=list(csv.DictReader((p/'sighting.csv').open()))
shots=[i+1 for i,(w,r) in enumerate(zip(q,q[1:]))if r['key']=='E'and w['key']=='Idle']
a,b=shots[1:];assert float(s[a]['opening'])<.22 and float(s[b]['opening'])>.88
samples=[]
for j in range(b-10,b):
 rgb=np.asarray(Image.open(p/('view_%05d.png'%j)).convert('RGB').resize((1600,900))).astype(float)
 center=rgb[439:459,733:867];d=center[:,:,2]-center[:,:,0];xy=(center.mean(-1)<157)&(d>5)
 samples.append([np.count_nonzero(xy),np.sum(xy.sum(0)>=3),np.percentile(center.mean(-1),15)])
v=np.median(samples,axis=0);print('Cool depth in gap: pixels, columns, p15 light',v)
assert v[0]>520 and v[1]>=69 and v[2]<146,'specular light has hidden the depth of the cut'
