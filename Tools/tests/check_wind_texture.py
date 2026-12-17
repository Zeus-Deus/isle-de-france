"""Upper-grade scuffs must be softer on the walk beside the water than on
higher wind-dried sand. Test variation by scale on the same downward camera.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='feet' and m['w']==1920
im=cv2.imread(str(p/'view_00000.png')).astype('f');s=im[44:466,219:1619,::-1];y=s@np.float32([.213,.715,.072]);sm=cv2.GaussianBlur(y,(0,0),3.7);lo=cv2.GaussianBlur(y,(0,0),.8);a=abs(lo-sm);lines=[]
for i in range(0,357,64):
 for j in range(0,1280,114):
  block=a[i:i+64,j:j+114];lines.append(np.median(block))
print('Texture contrast percentiles across 72 patches',np.percentile(lines,[5,50,95]));assert np.median(lines)>1.35 and np.percentile(lines,95)<4.4 and np.ptp(np.percentile(lines,[5,95]))>.44
