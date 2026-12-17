"""One HDR proof, two game exposures. Probe the shadow side of the nearest grove."""
from pathlib import Path
import sys,numpy as np,cv2
p,q=map(Path,sys.argv[1:]);
def regions(d):
 x=cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_COLOR).astype('f')
 h,w=x.shape[:2]; patch=x[:int(h*.50),:int(.265*w)]
 y=patch@np.array([.072192,.715169,.212639],dtype='f')
 return np.array([(y<9).mean(),(y<17).mean(),*np.percentile(y,[5,10,20,50])])
a=regions(p);print('baseline crushed fraction and luma percentiles',a);b=regions(q);print('current',b)
assert b[0]<max(.022,a[0]*.5) and b[2]>a[2]+2.,'lost usable dark foliage detail'
