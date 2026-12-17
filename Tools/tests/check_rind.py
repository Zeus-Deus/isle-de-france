"""Prove reduced seam bias at tree joins by reading frustum-matched
in-game images. Preserve the weathering and height variation of bark; the
fix must not fill cracks with a flat average or tint the rest of the beach.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='roots' and m['working_hdr'] and n['working_hdr']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert r[k]==s[k]
a,b=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f') for path in(p,q)]
zone=np.s_[288:768,520:1240];outer=np.s_[852:1050,1283:1880]
x,y=a[zone],b[zone];d=abs(x-y);print('Visible lower bole difference and control',np.percentile(d,[50,90,99]),np.median(abs(a[outer]-b[outer])))
assert np.mean(d>6)>.058 and np.median(abs(a[outer]-b[outer]))<2.1,'no localized relief response'
def texture(i):
 return np.array([np.std(i-cv2.GaussianBlur(i,(0,0),1.4)),np.percentile(i,91)-np.percentile(i,9),np.mean(i<5.),i.mean()])
u,v=texture(x),texture(y);print('Rind: fine / range / black / mean',np.round([u,v],3));assert v[0]>.82*u[0] and v[1]>.76*u[1] and v[2]<u[2]+.004 and abs(u[3]-v[3])<10.
