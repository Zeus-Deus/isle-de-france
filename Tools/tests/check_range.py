"""One fixed view each over the tide edge, foredune and ridge. These cameras
are not replacements for the signed walk and the original foot view."""
from pathlib import Path
import sys,json,numpy as np, cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route']=='reverse'
def metric(d):
 rgb=cv2.imread(str(d/'view_00000.png'))[:,:,::-1].astype('f');h,w=rgb.shape[:2];y=rgb@np.array([.213,.715,.072],dtype='f');
 shade=y[:int(h*.50),:int(.265*w)];sand=y[int(h*.66):int(h*.88),int(.24*w):int(.44*w)];sky=y[:int(h*.20),int(.70*w):]
 return np.array([np.percentile(shade,5),np.median(shade),np.std(shade),np.median(sand),np.std(sand),np.median(sky),np.mean(sand>230)])
a=metric(p);b=metric(q);print('canopy 5/50/std, sand 50/std, sky 50, bright sand',a.round(3),b.round(3))
assert b[0]>a[0]+4 and b[1]>a[1]+4 and b[0]<39,'black vegetation or flat lifted blacks'
assert 118<b[3]<204 and b[4]>7 and b[6]<.025 and np.abs(a[5]-b[5])<24,'preserve sand and sky'
