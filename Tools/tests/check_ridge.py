"""Keep the natural history artist's held-out views in the image suite."""
from pathlib import Path
import json, csv, sys, numpy as np, cv2
expected={'basalt':[-755,210,-107,-37], 'roots':[-635,762,128,-22], 'crown':[-495,894,153,47], 'valley':[1170,-60,87,11]};seen=set()
for t in sys.argv[1:]:
 p=Path(t);m=json.loads((p/'take.json').read_text());r=m['route'];assert r in expected,r;seen.add(r)
 row=next(csv.DictReader((p/'route.csv').open()));assert np.allclose([float(row[k])for k in ('x','y','yaw','pitch')],expected[r],atol=.07)
 x=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_GRAYSCALE);assert x.shape[0]>=900
 print(r,'luma 1/5/20/50/99:',np.percentile(x,[1,5,20,50,99]),'crushed',round((x<5).mean(),4))
 assert (x<5).mean()<.04 and np.median(x)>22 and (x>250).mean()<.025
assert expected.keys()==seen
