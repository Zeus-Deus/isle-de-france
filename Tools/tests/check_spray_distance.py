"""Check the intermediate distances in the inland framing independently
of the close-up. A partial fix that gives the nearest crown breathing space
but empties the rest of the trees still needs attention.
"""
from pathlib import Path
import sys,cv2,csv,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene

def crown(p):
 m=json.loads((p/'take.json').read_text());assert m['w']==1920 and m['h']==1080 and m['route']=='back' and m['working_hdr'] and m['live_sky']==1
 r=next(csv.DictReader((p/'route.csv').open()));c=scene(p)[0]@np.float32([.212639,.715169,.072192]);v=[]
 for crop in [np.s_[0:490,0:490],np.s_[0:520,1234:1920]]:
    y=c[crop];openair=y>1880.;mature=(y<840.).astype('uint8');inside=cv2.erode(mature,np.ones((7,7),'uint8'))
    v.append([np.mean(openair),np.mean(mature),np.mean(inside),np.mean(abs(y-cv2.GaussianBlur(y,(0,0),1.68))>641)])
 return np.array(v),[r[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split()]

(a,u),(b,v)=map(crown,map(Path,sys.argv[1:]));assert u==v
print('Sky fraction, full coverage, inner cluster, fragmented edge count',np.round([a,b],5))
assert np.min(b[:,2]/a[:,2])>.63,'under-resolved clusters visibly disintegrate'
assert np.mean(b[:,3]/a[:,3])<1.234,'thin strands look grainy against the sky'
assert .83<np.mean(b[:,0]/a[:,0])<1.295 and .85<np.mean(b[:,1]/a[:,1])<1.09,'filled gaps or dissipated the outer crown'
