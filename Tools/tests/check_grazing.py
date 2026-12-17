"""An actual rendered, localized response to capillary waves. No change
to the camera path, sun pose, motion blur, or sky dome is allowed."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='water' and m.get('spectral')==1 and n.get('spectral')==0,'no spectral comparison'
assert m['frames']==n['frames'] and m['frames']>=72
tracks=[list(csv.DictReader((s/'route.csv').open())) for s in (p,q)]
for a,b in zip(*tracks):assert all(a[k]==b[k]for k in ('world','yaw','pitch','roll','eyex','eyey','eyez','sun'))
s=[];hue=[];e=[]
for j in range(0,m['frames'],2):
 a,b=[cv2.imread(str(t/f'view_{j:05d}.png')) for t in (p,q)];h,w=a.shape[:2];rr=np.s_[round(h*.56):round(h*.92),round(w*.32):round(w*.86)]
 v=a[rr].astype('f');s.append(np.mean(cv2.absdiff(a,b)[rr].max(2)>11));hue.append((v[:,:,1]-v[:,:,2]).mean());e.append(cv2.resize(v[:,:,1],(96,54),interpolation=cv2.INTER_AREA))
e=np.stack(e);print('wave influence, G-R, temporal sigma',np.median(s),np.median(hue),np.median(np.std(e,axis=0)))
assert np.median(s)>.19 and 5<np.median(hue)<80 and np.median(e.std(0))>3
