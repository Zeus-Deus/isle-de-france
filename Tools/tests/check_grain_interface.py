"""Avoid an equally strong second solar highlight on the sand *under* the
free surface. Bound only a diagnostic bed-only view. A companion test checks
that highlights survive the complete view through the moving water layer.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);s=[]
for d in p,q:
    m=json.loads((d/'take.json').read_text());assert m['route']=='line' and m['w']==1920 and m['working_hdr']
    row=next(csv.DictReader((d/'route.csv').open()));pose=[row[k]for k in 'eyex eyey eyez yaw pitch roll world sun'.split()]
    if d==p:before=pose
    else:assert pose==before
    im=scene(d)[0];y=im@np.float32([.213,.715,.072]);a=y[642:858,1215:1630];bed=y[668:770,655:1015]
    s.append([np.percentile(a,90),np.median(a),np.median(bed),np.percentile(bed,93)-np.percentile(bed,7),np.median(y[65:210,108:954])])
a,b=np.array(s);print('Bare submerged bed: grazing Y p90 & median / Y median & contrast / sky',np.round([a,b],1))
assert b[0]<.64*a[0] and b[1]<.81*a[1] and .42*a[2]<b[2]<1.04*a[2] and b[3]>.34*a[3],'sand still reflects the sun like an exposed surface'
assert abs(b[4]/a[4]-1.)<.012,'do not reduce the actual sunlight'
