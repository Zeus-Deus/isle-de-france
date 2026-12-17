"""Close readback matched to actual camera. Evaluate pixels, not just a successful actor placement."""
from pathlib import Path
import sys,numpy as np,cv2,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='floor','need shaded floor camera'
a=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR);y=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype('f')
n=y[int(.26*len(y)):int(.84*len(y))]; white=np.mean(n>245); dark=np.mean(n<5); print('under filao: Y range P1,5,50,95,99, black & white fractions',np.round(np.percentile(n,[1,5,50,95,99]),1),dark,white)
assert dark<.06 and white<.04 and np.std(n)>14 and np.median(n)>42
