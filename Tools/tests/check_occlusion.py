"""For a fixed pose detect gaps between geometric shadow and the shaded
surface, or black flecks introduced by tracing near a simplified RT proxy.
A renderer change may shade terrain; it must not replace *lit* pale sand
with blocks of black. Compare shadow movement and sky separately.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route'] and m['route'] in ('feet','roots','shade','reverse') and m['working_hdr'] and n['working_hdr']
a,b=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert a[k]==b[k]
x,y=[cv2.imread(str(d/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f') for d in (p,q)]
block=x>94.;block[:355]=False
median=np.median(np.abs(x-y)[block]);d=np.mean((x-y)[block]>42.);rare=np.percentile((x-y)[block],99.7)
print('Lit pixel median change, dark outliers, P99.7 drop',m['route'],np.round([median,d,rare],5))
assert median<12. and d<.004 and rare<59.,'unphysical loss on lit surfaces with same sun'
