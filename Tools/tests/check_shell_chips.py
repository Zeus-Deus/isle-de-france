"""Between the obvious shells and the quartz flour there should be small,
irregular chips. Use the actual 2.25 mm map pitch and enforce both quiet
and deposited areas. In particular don't turn the whole beach to shingle.
"""
from pathlib import Path
import sys,numpy as np,cv2
p=Path(sys.argv[1]);img=cv2.imread(str(p/'T_Crumble.png'),-1);assert img.shape==(2048,2048,4)
a=img[:,:,3];isolated=(a>98).astype('u1');n,labels,st,cen=cv2.connectedComponentsWithStats(isolated,8)
area=st[:,cv2.CC_STAT_AREA];width=st[:,cv2.CC_STAT_WIDTH];height=st[:,cv2.CC_STAT_HEIGHT]
chip=(area>=25)&(area<146);blend=chip[labels]
hi=cv2.GaussianBlur(img[:,:,:3].astype('f'),(0,0),1.08);slope=np.linalg.norm(hi[:,:,1:3]/255.-.5,axis=2)
counts=blend.reshape(16,128,16,128).sum((1,3));print('Medium chips, area fraction, all grit, large, blank cells, dense cells, tilted',np.round([chip.sum(),blend.mean(),isolated.mean(),np.sum(area[1:]>245),(counts<7).mean(),(counts>120).mean(),np.mean(slope[blend]>.11)],6))
assert 244<=chip.sum()<=780 and .0032<blend.mean()<.011,'missing 13–30 mm shell fragments'
assert .011<isolated.mean()<.023 and np.sum(area[1:]>245)<5 and .13<(counts<7).mean()<.72 and (counts>120).mean()>.095,'continuous coarse wash'
assert np.mean(slope[blend]>.11)>.25 and np.mean(np.maximum(width[chip],height[chip])>=1.5*np.minimum(width[chip],height[chip]))>.19,'no broken outline or relief'
