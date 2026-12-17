"""Prevent a false vegetation artifact from black, completely unreadable rock ledges.
A naturally dark mineral must still show some reflected blue sky or brown in shadow."""
from pathlib import Path
import sys,cv2,numpy as np,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='basalt','no fixed basalt probe'
a=cv2.imread(str(p/'view_00000.png'));h,w=a.shape[:2];y=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype('f');r=y[int(.355*h):int(.754*h),int(.24*w):int(.72*w)];q=np.percentile(r,[.5,2,10,50,90]); print('Volcanic ledge P0.5,2,10,50,90 and black floor area',np.round(q,2),np.mean(r<5))
assert q[1]>5 and q[2]>15 and q[4]-q[1]>38 and np.mean(r<5)<.013
