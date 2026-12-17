"""A sharp crescent on the facing thumb should not survive a unified web.
The outline may shift slightly; test the native take and a paired hidden-arm control, not a crop alone."""
import cv2,numpy as np,sys,json,csv
from pathlib import Path
cv2.setNumThreads(1)

def sample(d):
 m=json.loads((d/'take.json').read_text());pose=next(csv.DictReader((d/'route.csv').open()));assert m['visible_arms']==1 and m['w']==1920 and m['route']=='feet' and m['frames']==1
 scene=cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_COLOR).astype('f')@np.float32([.072,.715,.213]);box=scene[750:787,1291:1341];c=cv2.GaussianBlur(box,(0,0),3.7)-box
 stats=np.array([np.sum(c>26.),np.percentile(c,99),np.mean(box>130.),np.median(scene[221:440,617:1354])]);print(d.name,'crease count, tail, coverage, sand',stats.round(4));return stats,[pose[k] for k in ('world','eyex','eyey','eyez','yaw','pitch','roll','sun','sun_kelvin','sun_lux','sky_scale')]
(a,s),(b,t)=map(sample,map(Path,sys.argv[1:]));assert s==t and abs(a[3]-b[3])<3.
assert b[0]<a[0]*.58 and b[1]<a[1]*.83 and b[2]>.5, 'the thumb slot still catches the eye'
