"""Dry reef flour: a paler but not clipped base, finer contrast at less than
an arm's length. Evaluate in uneven light through the full game camera.
"""
from pathlib import Path
import sys,cv2,numpy as np,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route'] and n['route'] in ('detail','feet') and (m['w'],n['w'])==(1920,1920)
u,v=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(abs(float(u[k])-float(v[k]))<.016 for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
def probe(d):
 c=cv2.imread(str(d/'view_00000.png'))[180:530,475:1246,::-1].astype('f');y=c@np.array([.213,.715,.072],dtype='f');g=cv2.GaussianBlur(y,(0,0),1.2);h=cv2.GaussianBlur(y,(0,0),4.6);w=cv2.GaussianBlur(y,(0,0),17.)
 return np.array([np.median(y),np.median(c[:,:,0]-c[:,:,2]),np.median(abs(y-g)),np.median(abs(g-h)),np.median(abs(h-w)),(c.max(2)>249).mean(),np.std(y)])
a,b=map(probe,(p,q));print(m['route'],'Y, warmth, fine/medium/coarse contrast, clipped, sigma',np.round([a,b],3))
assert b[0]>a[0]+3 and b[0]<212 and b[5]<.022 and b[1]<a[1]*.95 and b[1]>11,'missing a pale but warm highlight'
assert .33*a[3]<b[3]<.89*a[3] and .38*a[4]<b[4]<1.05*a[4],'ridges and shell contrast remain too coarse'
assert b[2]>.5*a[2] and b[2]/b[3]>1.09*a[2]/a[3] and b[6]>6.,'not enough fine sand detail in captured view'
