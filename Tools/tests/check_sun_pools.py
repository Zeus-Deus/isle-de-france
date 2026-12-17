"""One nearshore look at a controlled time. Real illuminated sand should
have distinct gaps in the caustic net and a few very bright folds. Compare
registered ROIs; preserve the specular streak on the opposite side.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
u,v=map(Path,sys.argv[1:]);m,n=(json.loads((x/'take.json').read_text()) for x in (u,v));assert m['w']==n['w']==1920 and m['h']==n['h']==1080 and m['route']==n['route']=='water'
a,b=[next(csv.DictReader((x/'route.csv').open())) for x in (u,v)]
assert all(a[k]==b[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
def profile(p):
 c=cv2.imread(str(p/'view_00000.png')).astype('f');y=c@np.float32([.072,.715,.213]);bed=y[340:940,592:1792];lo=cv2.GaussianBlur(bed,(0,0),12.8);mag=cv2.GaussianBlur(bed,(0,0),1.04)-lo
 sd=mag.reshape(6,100,12,100).std((1,3));pts=np.percentile(sd,[15,50,85]);z=np.abs(mag)/np.maximum(50.,lo)
 return np.r_[np.percentile(mag,[25,70,95,99]),pts,pts[2]/pts[0],np.median(lo),np.mean(z>.145),np.mean(bed>244.),np.mean(y[200:660,0:325]>230.)]
x,y=map(profile,(u,v));print('Folds p25/70/95/99, patch SD, envelope ratio, Y, bright filaments, clipped, glint share',np.round([x,y],4))
assert y[7]>1.065*x[7] and y[1]<x[1]*.969 and y[3]>.928*x[3],'uniform carpet of light'
assert .95<y[8]/x[8]<1.05 and .74*x[9]<y[9]<1.40*x[9] and y[10]<.01 and abs(y[11]-x[11])<.021,'not a matched optical regime'
