"""Measure the 1.6 m sightline, not a drone or invented overhead photograph.
Keep moving faceted reflections while giving the sand bed higher transmission."""
from pathlib import Path
import sys,cv2,numpy as np,json,csv

def metric(p):
    p=Path(p);m=json.loads((p/'take.json').read_text());assert m['route']=='water'
    im=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR).astype('f')[:,:,::-1];h,w=im.shape[:2];assert (w,h)==(1600,900)
    rgb=im[int(.47*h):int(.84*h),int(.39*w):int(.88*w)];y=rgb@np.array([.213,.715,.072],dtype='f');soft=cv2.GaussianBlur(y,(0,0),sigmaX=22.);detail=cv2.GaussianBlur(y,(0,0),sigmaX=1.5)-cv2.GaussianBlur(y,(0,0),sigmaX=9.)
    return np.array([np.percentile(soft,5),np.median(soft),np.std(detail),np.percentile(detail,99),rgb[:,:,1].mean()-rgb[:,:,0].mean(),rgb[:,:,2].mean()-rgb[:,:,0].mean()])
a,b=map(metric,sys.argv[1:]);print('Bed: P5, median, moving-band sigma, P99, green-red, blue-red')
print('Original',np.round(a,2),'current',np.round(b,2))
assert b[0]>a[0]*1.17 and b[1]>a[1]*1.09,'deep shadow band under shallows'
assert b[2]>a[2]*.94 and b[3]>a[3]*1.14,'insufficient bright folds'
assert 12<b[4]<72 and b[5]>5,'keep a turquoise wash over warm sand'
