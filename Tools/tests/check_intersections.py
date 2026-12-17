"""Full-resolution shoreline rock witness. Compare only physical changes with
fixed time, material-independent pose and a genuine no-warp negative control.
Sky, optical field and dry beach must remain live and consistent in every pass.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
base,q,control=map(Path,sys.argv[1:]);allp=[base,q,control]
m=[json.loads((x/'take.json').read_text())for x in allp]
assert all(x['route']=='line' and x['w']==1920 and x['working_hdr'] for x in m)
assert m[1].get('refract')==1 and m[2].get('refract')==0,'no matched screen-parallax control'
r=[next(csv.DictReader((p/'route.csv').open()))for p in allp];assert all(k[kk]==r[0][kk]for k in r[1:]for kk in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'))
x,y,z=[cv2.imread(str(p/'view_00000.png')).astype('f') for p in allp]
def study(c):
 d=np.abs(c-z).mean(2);h=d[594:728,140:626];w=d[637:788,723:1147];sun=d[:355];return np.array([np.mean(h>21),np.percentile(h,96),np.mean(w>7),np.mean(sun>7)])
a,b=map(study,(x,y));print('Warp around emergent rock, p96 light, open water and sky: ',np.round([a,b],5))
assert b[0]<a[0]*.78 and b[1]<a[1]*.83,'false depth over the exposed lip'
assert b[2]>.01 and b[2]>.68*a[2] and b[3]<.001,'lost unoccluded refraction or changed sky'
