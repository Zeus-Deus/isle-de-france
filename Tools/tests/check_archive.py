"""The field packet must be readable as soon as the player can turn its page.
This capture tests the right-hand writing, not the photo, the binding or a HUD.
"""
from pathlib import Path
import sys,json,csv,math,cv2
import numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='archive' and m['hw_lumen']==1 and m['body'] and m['rate']>=20 and not m['pending']
assert len(q)==m['frames'] and all(i['driver']=='input' and int(i['pending'])==0 for i in q)
assert {r['key'] for r in q}=={'Idle','N','E','W'}
assert [r['key'] for a,r in zip(q,q[1:]) if r['key']!='Idle' and r['key']!=a['key']]==list('NENWEEN')
assert math.dist([float(q[0][i])for i in 'xy'],[float(q[-1][i])for i in 'xy'])>460
assert int(q[-1]['steps'])-int(q[0]['steps'])>8
log=p.with_suffix('.log').read_text(errors='replace');assert log.count('LEMURIA exposed frame at shore, archive 1')==1

def note(t):
    n=round(t*m['rate']);src=cv2.imread(str(p/f'view_{n:05d}.png'),0);assert src is not None
    a=cv2.resize(src,(1600,900),interpolation=cv2.INTER_AREA)[186:638,860:1190]
    return [a.mean(),np.percentile(a,80)-float(np.percentile(a,2)),cv2.Laplacian(a,cv2.CV_32F).std()]

early=np.median([note(t) for t in (1.72,1.96,2.2)],axis=0)
late=np.median([note(t) for t in (4.38,4.78,5.14)],axis=0)
print('First settled writing / last view (mean, ink range, edge energy)',early.round(2),late.round(2),flush=True)
assert early[2]>6.8 and early[2]>.69*late[2], 'delayed sharpness or unresolved lettering'
assert early[1]>40 and early[0]>106 and late[0]<214,'paper outside reading range'
assert -9<float(q[round(18.76*m['rate'])]['pitch'])<3 and 70<float(q[-1]['yaw'])<110
print('Native N / E, walking, viewfinder, shutter, route and inland turn passed')
