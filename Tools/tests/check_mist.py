"""The near camera stays identical; only distant optical depth should change.
Check the masked cliff and distant sea in matched 16:9 review views."""
from pathlib import Path
import sys,json,cv2,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route'] and n.get('sea_mist',0)>0,'missing eye-height air mass'
f=[next(csv.DictReader((x/'route.csv').open())) for x in (p,q)];assert all(f[0][k]==f[1][k]for k in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'))
x,y=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_COLOR).astype('f') for path in (p,q)];h,w=x.shape[:2];delta=np.mean(abs(x-y),2);low=delta[int(h*.78):];mid=delta[int(h*.31):int(h*.57)]
print('Change in foreground vs distance p50,90,98',np.round(np.percentile(low,[50,90,98]),3),np.round(np.percentile(mid,[50,90,98]),3))
assert np.median(low)<3.2 and np.percentile(mid,98)>np.median(low)+1.,'near shore lost or no perspective change'
