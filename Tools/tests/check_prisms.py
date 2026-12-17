"""Full-scale contact in the receiving medium. Peak refraction bands must
get narrower and a little brighter across many pockets; boosting the exposure
or dropping the visible water to black should never pass this control."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='water' and m['working_hdr'] and n['working_hdr']
tr=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert tr[0][k]==tr[1][k],k
def folds(x):
 rgb=cv2.imread(str(x/'view_00000.png'))[299:803,631:1751,::-1].astype('f');y=rgb@np.float32([.213,.715,.072]);a=cv2.GaussianBlur(y,(0,0),1.28)-cv2.GaussianBlur(y,(0,0),6.8);patches=a.reshape(7,72,8,140)
 return np.array([np.median(y),np.median(rgb[:,:,1]-rgb[:,:,0]),(y>235.).mean(),np.std(a),np.percentile(a,97),np.median(np.percentile(patches,98,axis=(1,3)))])
a,b=map(folds,(p,q));print('mid luminance, turquoise, clip, local SD, upper glints and median local peak',np.round([a,b],4));assert .86*a[0]<b[0]<1.09*a[0] and b[1]>15 and b[2]<.024
assert b[3]>a[3]*1.09 and b[4]>a[4]*1.095 and b[5]>a[5]*1.09,'still soft in the shallows'
