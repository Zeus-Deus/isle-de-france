"""The lower shaded slopes should separate from the gold cliffs. Compare a fixed
standing 1920x1080 view of the same terrain with the original icosahedral crowns."""
from pathlib import Path
import sys,cv2,numpy as np,json

def study(d):
    p=Path(d);assert json.loads((p/'take.json').read_text())['route']=='back'
    im=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR)[:,:,::-1].astype('f');h,w=im.shape[:2];assert (w,h)==(1920,1080)
    rgb=im[450:545,813:1121];y=rgb@np.array([.213,.715,.072],dtype='f');d1=y-cv2.GaussianBlur(y,(0,0),1.6);d2=y-cv2.GaussianBlur(y,(0,0),6)
    return np.array([y.mean(),y.std(),*rgb.mean((0,1)),np.std(d1)/np.std(d2),np.percentile(y,3)])
a,b=map(study,sys.argv[1:]);print('hillside Y, SD, RGB, fine fraction, lows',np.round(a,3),'to',np.round(b,3))
assert b[0]<a[0]*.91 and b[0]>59 and b[6]>19,'flat or crushed hillside'
assert b[2]/b[3]<a[2]/a[3]-.032,'apron still reads yellow rather than green'
assert b[5]>a[5]*1.05,'no increase in fine leaf breakup'
