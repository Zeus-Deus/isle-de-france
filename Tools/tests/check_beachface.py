"""Measure relief from the fixed game cameras, not the source normal map.
Absorb a slight lift in sun return but reject broad mud stains, contrast
from clipped pixels or a simple sharpen applied to the entire photograph.
"""
from pathlib import Path
import numpy as np,sys,json,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route'] and m['working_hdr'] and n['working_hdr']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert r[k]==s[k],k
a,b=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f') for path in(p,q)]
zone={'back':np.s_[877:1066,277:789],'walk':np.s_[754:1001,915:1638],'shade':np.s_[827:1053,612:1487],'feet':np.s_[86:470,365:1421],'reverse':np.s_[820:1036,330:860]}[m['route']]
def detail(v):
 c=v[zone];lo=cv2.GaussianBlur(c,(0,0),1.25);mid=cv2.GaussianBlur(c,(0,0),5);wide=cv2.GaussianBlur(c,(0,0),26)
 return np.array([np.median(c),np.percentile(abs(c-lo),68),np.percentile(abs(lo-mid),68),np.percentile(abs(mid-wide),68),np.mean((c<5)|(c>250))])
u,v=detail(a),detail(b);print(m['route'],'Median / fine / meso / dune / blown',np.round([u,v],3))
assert v[2]>u[2]*1.18 and v[1]>.95*u[1] and v[1]>1.4,'unbroken blank sand'
assert v[2]<max(14.,u[2]*3.) and v[3]<max(15.,u[3]*1.6) and abs(v[0]-u[0])<15 and v[4]<u[4]+.01,'crunch, stains or clipping'
if m['route']!='feet':assert np.median(abs(a[:159,407:1230]-b[:159,407:1230]))<2.,'nonlocal change in sky'
