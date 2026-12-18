"""Inspect the astern sight line with both hands still carrying the brake load.
A diagnostic colour bound is not human approval; inspect the full-size view."""
from pathlib import Path
import sys,csv,math,numpy as np
from PIL import Image
p=Path(sys.argv[1]);air=list(csv.DictReader((p/'wing.csv').open()));q=list(csv.DictReader((p/'route.csv').open()));areas=[]
for i in range(0,len(q),4):
 r,w=q[i],air[i];relative=(float(r['yaw'])-math.degrees(float(w['heading']))+180)%360-180
 if not(w['phase']=='free' and 28.<float(w['time'])<36. and relative< -113 and float(r['pitch'])< -39.):continue
 assert w['sail']=='1' and float(w['error'])<.15 and float(w['head_gap'])>11
 with Image.open(p/f'view_{i:05d}.png')as im:
    x,y=im.size;red,green,blue=np.asarray(im.convert('RGB').crop((round(.267*x),round(.184*y),round(.733*x),round(.862*y))),dtype=float).transpose(2,0,1)
    areas.append(((blue>red*1.12)&(blue>red+15)&(blue>green*1.025)).mean())
assert len(areas)>=21
print('Astern sleeve median / p95',np.round(np.percentile(areas,[50,95]),4),'in',len(areas),'samples');assert np.median(areas)<.165 and np.percentile(areas,95)<.29,'sleeve covers primary astern view'
