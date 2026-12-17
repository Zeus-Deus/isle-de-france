"""Tightly bound viewer comparison of wave facets and foam. Separate the
actual optically relevant layer from the many names used by older projects.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1600 and m['route']==n['route']=='shade' and m['frames']==n['frames']==90
poses=[list(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(all(r[k]==s[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split()) for r,s in zip(*poses))
def stats(path):
 layers=[];section=[]
 for i in range(0,m['frames'],2):
  frame=cv2.imread(str(path/f'view_{i:05d}.png'))
  roi=frame[398:490,697:1215,::-1].astype('f');y=roi@np.float32([.213,.715,.072]);short=cv2.GaussianBlur(y,(0,0),1.25);mid=cv2.GaussianBlur(y,(0,0),5.)
  layers.append([np.mean(roi[:,:,1]-roi[:,:,0]),np.percentile(abs(short-mid),75),np.std(y-short),np.std(mid),np.percentile(y,98),np.mean(roi.min(2)>240),np.mean(y)])
  section.append(cv2.resize(mid,(128,23)))
 return np.r_[np.median(layers,axis=0),np.median(np.std(section,axis=0))]
a,b=map(stats,(p,q));print('G-R, medium & fine, low frequency SD, 98%, white fraction, mean, temporal SD',np.round([a,b],3));assert b[0]>a[0]*1.09 and b[1]>a[1]*1.12 and b[2]>.93*a[2] and b[3]>a[3]*.84,'still flat or creamy'
assert 10.<b[0]<61. and b[5]<.04 and .77*a[6]<b[6]<a[6]*1.02 and b[7]>a[7]*.71
