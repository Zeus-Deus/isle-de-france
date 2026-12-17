"""Keep the last approach to each boundary visually porous, not a row of
large interpenetrating identical dishes. Test in camera space after reseating."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route']=='north'
def metric(d):
 rgb=cv2.imread(str(d/'view_00000.png'));h,w=rgb.shape[:2];y=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY);ref=y[round(h*.371):round(h*.581),round(w*.32):round(w*.69)].astype('f')
 return np.array([np.mean(ref<65),np.mean(ref<98),np.median(ref),np.std(ref)])
a=metric(p);b=metric(q);print('Dark fraction <65/98, median and variation',a.round(3),b.round(3));assert b[0]<a[0]*.91 and b[1]<a[1]*.92 and b[3]>15,'artificial wall not broken up'
