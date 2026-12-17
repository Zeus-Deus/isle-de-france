"""Dry-side change, independently of sun and cloud motion. Expect extra
fallen material but not a row of dark splotches or a reskin of the sky.
"""
from pathlib import Path
import sys,cv2,numpy as np,csv,json
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert r[k]==s[k],k
a,b=[cv2.imread(str(path/'view_00000.png'),cv2.IMREAD_GRAYSCALE).astype('f') for path in(p,q)]
sky=np.s_[53:144,862:1082];ground=np.s_[842:1072,290:1644];A,B=a[ground],b[ground];d=A-B
specks=(d>48)&(A>98);change=(np.abs(d)>19);print('Visible curled leaves, local contrast and sky shift',np.round([specks.mean(),change.mean(),np.abs(a[sky]-b[sky]).mean()],5))
assert n['instances']>m['instances'] and .001<int(specks.sum())/d.size<.097 and .013<change.mean()<.37
assert np.abs(a[sky]-b[sky]).mean()<2.3 and (B<5).mean()<(A<5).mean()+.002
