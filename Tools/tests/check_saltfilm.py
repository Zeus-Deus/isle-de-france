"""Distant intertidal surfaces stay saturated; the moving leading edge
wets and drains on stone at beach level. Verify the effect on the authored
stone, including both shade and long glancing highlights."""
from pathlib import Path
import sys,numpy as np,cv2,json
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='basalt' and m['frames']==n['frames'] and m['wash_rocks']==1 and n['wash_rocks']==0
far=[];near=[];area=[]
for j in range(0,m['frames'],2):
 a,b=[cv2.imread(str(path/f'view_{j:05d}.png'),cv2.IMREAD_REDUCED_COLOR_2) for path in (p,q)];f=abs(a.astype('f')-b.astype('f')).mean(2);h,w=f.shape
 far.append(np.mean(f[:int(.13*h)]>11));sl=f[int(.16*h):int(.81*h),:];near.append(np.mean(sl>14));area.append(cv2.resize(sl,(98,51),interpolation=cv2.INTER_AREA))
s=np.stack(area);print('Offshore, on rocks, p10,50,90',np.percentile(far,[10,50,90]),np.percentile(near,[10,50,90]),'changing area',np.mean(s.std(0)>1.75))
assert np.median(near)>1.25*np.median(far) and np.mean(s.std(0)>1.75)>.012, 'rock wetting dominated by permanently submerged shelf'
