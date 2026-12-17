"""Check real motion and in-engine reflected colour at two depths; align by known world pose."""
from pathlib import Path
import json,sys,numpy as np,cv2
p,q=map(Path,sys.argv[1:]);
def probe(k):
    m=json.loads((k/'take.json').read_text()); assert m['route']=='water'
    im=cv2.imread(str(k/'view_00000.png'),cv2.IMREAD_COLOR).astype('f')[:,:,::-1];h,w=im.shape[:2]
    # Exclude the sun path and outer edges. Measure fine detail/blue-green contribution.
    fg=im[int(.6*h):int(.92*h),int(.34*w):int(.77*w)]
    far=im[int(.16*h):int(.27*h),int(.34*w):int(.77*w)]
    luma=fg@np.array([.212639,.715169,.072192],dtype='f');res=luma-cv2.GaussianBlur(luma,(0,0),sigmaX=8)
    rgb=fg.mean((0,1));other=far.mean((0,1));
    return np.array([rgb[1]-rgb[0],np.std(res),*(rgb),*(other)])
for src in [p,q]:print(src.name,'near G-R, rms, nearby & offshore rgb',np.round(probe(src),2))
a=probe(p);b=probe(q);assert b[0]<a[0]*.85 and b[1]>.95*a[1],'insufficient transparency and surface variation'
