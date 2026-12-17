"""Look-down garment test: reject boxy ribs or an image-space blur. The
fibre response should reduce selectively on the close, rumpled indigo shirt;
preserve the canvas lace, toe scuffs, exposure and detailed sand response.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='feet' and m['working_hdr'] and n['working_hdr']
assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
a,b=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_COLOR).astype('f') for path in(p,q)]
# The center hem is lit by blue skylight and a strong warm sand return.
# In the immutable reference its median B-R=26, G-R=13; don't threshold
# it like a saturated blue garment. Test an interior, off-seam crop.
body=np.s_[916:1072,719:1192];shirtMask=lambda im: (im[:,:,0]>im[:,:,2]+11.)&(im[:,:,1]>im[:,:,2]+4.)&(im[:,:,0]>33.)
def stats(img):
 c=img[body];f=shirtMask(c).astype('u1');t=cv2.erode(f,np.ones((7,7),'u1')).astype(bool);g=c[:,:,1];lo=cv2.GaussianBlur(g,(0,0),1.2);zone=cv2.GaussianBlur(g,(0,0),10.);rough=cv2.GaussianBlur(g,(0,0),24.)
 assert t.mean()>.215,'blue shirt invisible';return np.array([t.mean(),np.std((g-lo)[t]),np.std((lo-zone)[t]),np.std((zone-rough)[t]),np.median(g[t]),np.median((c[:,:,0]-c[:,:,2])[t])])
u,v=stats(a),stats(b);d=np.mean(abs(a-b),axis=2);print('Visible area / fine / meso / folds / mean G / blue-red',np.round([u,v],3),'change shirt, reference',np.round([np.mean(d[body]>6),np.median(d[:571])],2));assert .33*u[1]<v[1]<.84*u[1] and np.mean(d[body]>6)>.087,'silk moiré or no shirt-specific response'
assert v[3]>.69*u[3] and v[5]>11 and abs(u[4]-v[4])<13 and np.median(d[:571])<1.6 and np.mean(d[:571]>8)<.03,'blurred garment / unrelated shift'
