"""One fixed image composition of the cliff under low western light."""
from pathlib import Path
import sys,numpy as np,cv2
im=cv2.imread(str(Path(sys.argv[1])/'view_00000.png'),cv2.IMREAD_COLOR);h,w=im.shape[:2];q=im[int(.24*h):int(.44*h),int(.444*w):int(.565*w),::-1].astype('f')
y=q@np.array([.212639,.715169,.072192],dtype='f'); high=q[y>np.percentile(y,65)];shade=q[y<np.percentile(y,15)];rgb=high.mean(0)
print('West face sunlit vs shaded RGB',np.round(rgb,1),np.round(shade.mean(0),1),'luma spread',np.round([y.mean(),y.std()],1))
assert rgb[0]-rgb[2]>35 and rgb[0]>rgb[1]*1.085 and rgb[1]>rgb[2]*1.06,'rock face lacks a golden key'
assert high.mean()>90 and high.mean()<222 and shade.mean()/high.mean()>.20
