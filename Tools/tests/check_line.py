"""Keep the offshore band distinguishable in the same-height view over the lagoon.
The reef is a thin witness at this height, not white clouds painted on the horizon."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='line','no steady eye-height reef study'
im=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR)[:,:,::-1].astype('f');h,w=im.shape[:2];assert (w,h)==(1920,1080)
rgb=im[round(h*.475):round(h*.56),int(.41*w):int(.79*w)];rows=rgb.mean(1);rb=rows[:,2]-rows[:,0];Y=rows@np.array([.213,.715,.072]);j=np.argmax(abs(np.diff(Y)))
print('Horizon scan max contrast',j,np.abs(np.diff(Y)).max(),'row means RGB',np.round(rows[::5],1).tolist());print('range green-blue',np.ptp(rows[:,1]-rows[:,2]))
assert rb.max()>17 and np.ptp(Y)>21,'no distinct ocean band'; assert np.max(np.mean(rgb.min(axis=2)>245,axis=1))<.17,'continuous white seam'
