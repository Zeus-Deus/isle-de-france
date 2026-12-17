"""Distinct washes of debris around driftwood. Use the local grain orientation,
not the same two large coral samples and grass fan placed beside every branch."""
from pathlib import Path
import sys,cv2,json,numpy as np
p=Path(sys.argv[1]); m=json.loads((p/'take.json').read_text());assert m['route'] in ('detail','coral')
a=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR);h,w,_=a.shape;roi=a[int(.17*h):int(.79*h),int(.21*w):int(.84*w)].astype('f')
y=roi@np.array([.072,.715,.213]);r=roi[:,:,2];b=roi[:,:,0];d=abs(y-cv2.GaussianBlur(y,(0,0),3.))
brown=(y<116)&(r>b*1.35);bright=(y>199)&(d>8);a=np.array([brown.mean(),bright.mean(),np.mean(d>20.),np.mean(y<15)])
print('Natural deposits, pale chips, contour and black fraction',a.round(5));assert .0024<a[0]<.16 and .00012<a[1]<.29 and a[2]>.017 and a[3]<.02,'missing or crowded tideline grouping'
