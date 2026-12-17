"""Dark, not featureless. The tall, narrow ravine separating two shoulders
needs a few exposed projections; retain its shadow and the nearby spine.
Measure actual visual results in a single camera and compare at the same sun.
"""
from pathlib import Path
import sys, numpy as np, cv2, csv, json
p,q=map(Path,sys.argv[1:]);m,n=(json.loads((d/'take.json').read_text()) for d in (p,q))
assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr']
tr=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert tr[0][k]==tr[1][k],k
def stats(path):
 c=cv2.imread(str(path/'view_00000.png'))[:,:,::-1].astype('f')
 y=c@np.float32([.213,.715,.072]);g=y[270:359,823:840];edge=y[256:364,846:866];s=cv2.GaussianBlur(g,(0,0),1.6)
 # Look for texture inside the shadow. Don't just brighten a missing face.
 return np.array([np.mean(g<68),np.percentile(g,8),np.percentile(g,66),np.mean(s>97),np.std(s-cv2.GaussianBlur(s,(0,0),5)),np.median(edge),np.mean(g<35)])
a,b=map(stats,[p,q]);print('Shade, p8/66, lit steps, local texture, arris, black',np.round([a,b],3))
assert .09<b[0]<.63 and b[3]>a[3]+.117 and b[2]>85 and b[1]>32,'deep black slot without occasional ledges'
assert b[4]>a[4]*1.18 and b[5]>b[1]+35. and b[6]<.025,'no texture in gully or lost the flank'
