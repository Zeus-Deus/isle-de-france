"""Frozen water view: avoid a flat, striped reflection that follows a
single sine wave. Sample the full-resolution sea surface away from sky and
vegetation. Retain the highlight tail and transmitted blue-green light.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='water' and m['working_hdr'] and n['working_hdr']
tr=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert tr[0][k]==tr[1][k],k
def survey(path):
 c=cv2.imread(str(path/'view_00000.png'))[:,:,::-1].astype('f');panel=c[281:662,690:1659];y=panel@np.float32([.213,.715,.072]);sm=cv2.GaussianBlur(y,(0,0),1.11);lo=cv2.GaussianBlur(y,(0,0),10.);a,b=np.gradient(sm-lo)
 angles=np.arctan2(a,b);intensity=np.minimum(11.,np.hypot(a,b));dir=abs(np.average(np.exp(2j*angles),weights=intensity));highlights=c[172:813,28:571].min(2)
 return np.array([dir,np.std(sm-lo),np.std(y-sm),np.median(panel[:,:,1]-panel[:,:,0]),np.percentile(highlights,98),np.mean(highlights>246),np.ptp(np.percentile(y,[13,87]))])
u,v=map(survey,(p,q));print('direction, medium & short waves, colour, glints, clip, dynamic range',np.round([u,v],4))
assert (v[0]<u[0]*.91 or v[1]>u[1]*1.17) and v[-1]>.95*u[-1] and v[2]>.85*u[2],'still a lifeless single direction'
assert 0<v[3]<100. and v[4]>.86*u[4] and v[5]<max(.096,u[5]*1.1),'glints or water lost'
