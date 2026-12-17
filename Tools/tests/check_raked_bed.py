"""Compare a uniform uncut 43a dry-ground baseline with the revised shell
bed. Shell chips are small bright and dark grains under the same direction
of daylight; the sand should not become coarse or noisy everywhere."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
u,v=map(Path,sys.argv[1:]);m,n=(json.loads((x/'take.json').read_text()) for x in (u,v));assert m['w']==n['w']==1920 and m['h']==n['h']==1080 and m['route']==n['route']=='back'
a,b=[next(csv.DictReader((x/'route.csv').open())) for x in (u,v)]
assert all(a[k]==b[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
def profile(p):
 c=cv2.imread(str(p/'view_00000.png')).astype('f');y=c@np.float32([.072,.715,.213]);dry=y[910:1054,284:1628];d=cv2.GaussianBlur(dry,(0,0),1.1);low=cv2.GaussianBlur(dry,(0,0),4.6)
 q=np.abs(d-low)/np.maximum(28,low);b=q.reshape(3,48,28,48);pt=np.percentile(b,98.5,axis=(1,3));return np.r_[np.percentile(pt,[10,50,80]),np.mean(q>.125),np.median(abs(dry-d)),np.mean((dry>243.)|(dry<5.))]
x,y=map(profile,(u,v));print('Local light on calcite P10/50/80, small contrasts, fine-scale noise, clip',np.round([x,y],5))
assert y[1]>1.065*x[1] and y[2]>1.06*x[2] and y[3]>x[3]*1.18,'dry ground still level'
assert y[0]<x[0]*1.34 and y[4]<1.28*x[4] and y[5]<.01,'grit or sharpened floor'
