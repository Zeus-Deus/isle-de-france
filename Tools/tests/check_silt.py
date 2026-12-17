"""Weathered sand on the lowest bark must remain localized, not tint the trees.
The high branches and the sky serve as fixed negative controls."""
from pathlib import Path
import json,sys,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='roots' and m['w']==n['w']==1920 and m['h']==n['h']==1080
r=[next(csv.DictReader((x/'route.csv').open()))for x in (p,q)]
for k in ('eyex','eyey','eyez','yaw','pitch','world','sun'):assert abs(float(r[0][k])-float(r[1][k]))<.01
x,y=[cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_REDUCED_COLOR_2).astype('f') for d in (p,q)]
d=abs(y-x).mean(2);h,w=d.shape;top=d[:int(h*.25)];b=d[int(h*.41):int(h*.86),:];v=(np.mean(b>13),np.mean(top>13),np.percentile(b,99.95))
print('Changed local face / control / p99.95:',np.round(v,5));assert .002<v[0]<.14 and v[0]>v[1]*3 and v[2]>24,'no localized soft sand contact'
