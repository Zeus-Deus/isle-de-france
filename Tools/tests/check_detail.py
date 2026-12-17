"""Optics and image quality probes for the same, specifically arm's-length area.
Runs on captured scene views, never the source textures or a concept image."""
from pathlib import Path
import sys,json,cv2,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='detail' and m['body']
a=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_COLOR);y=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype('f')
s=y-y.mean();blur=cv2.GaussianBlur(y,(0,0),3.4);res=y-blur
print('detail contact, luma mean & sigma, local sigma, >12 edge fraction',np.round([y.mean(),s.std(),res.std(),(abs(res)>12).mean()],3))
assert s.std()>12 and res.std()>2.2
assert np.mean(y<4)<.035 and np.mean(y>248)<.027
