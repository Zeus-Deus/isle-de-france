"""Selective comparison of the even exposure and tropical afternoon. The sky
must gain a blue opening and show brighter cloud edges without shifting the
sun direction, painting midtones or clipping the beach. Frozen 88° game camera.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='walk' and m['working_hdr'] and n['working_hdr']
assert m['live_sky']==n['live_sky']==1
r,s=[next(csv.DictReader((d/'route.csv').open())) for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split(): assert r[k]==s[k],k
def stats(path):
 c=cv2.imread(str(path/'view_00000.png'))[:,:,::-1].astype('f');x=c[17:305,40:830,:];y=x@np.float32([.213,.715,.072]);blue=x[:,:,2]-x[:,:,0];warm=c[797:1004,1024:1508];w=warm@np.float32([.213,.715,.072]);specks=(x.min(2)>248).mean()
 return np.array([np.median(blue),np.percentile(blue,73),np.percentile(y,88)-np.percentile(y,13),np.percentile(y,90),np.median(w),np.median(warm[:,:,0]-warm[:,:,2]),specks])
a,b=map(stats,(p,q));print('B-R, cloud range, 90th, berm Y & R-B, sky clip',np.round([a,b],3));assert b[0]>a[0]+7 and b[1]>a[1]+6 and b[2]>a[2]*.86 and b[3]>a[3]*.941,'flat, dark or grey'
assert 155<b[4]<214 and 8.<b[5]<49 and b[-1]<.017 and b[1]<123
