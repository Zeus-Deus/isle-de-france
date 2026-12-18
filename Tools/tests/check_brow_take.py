"""Guard the visibility step during passage of the real mask at the second pool."""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate'];assert m['route']=='tideline' and fps==24
rows=list(csv.DictReader((p/'gate.csv').open()));assert len(rows)==m['frames']
u=np.asarray([float(k['mask'])for k in rows]);edges=np.flatnonzero((u[1:]>.5)!=(u[:-1]>.5))+1
assert len(edges)==2 and max(np.abs(np.diff(u)))*fps<1.66
cv2.setNumThreads(1)
for i in edges:
    prev=None;measure=[]
    for j in range(i-22,i+21):
        x=np.memmap(p/('view_%05d.bgra'%j),'u1','r',shape=(m['h'],m['w'],4))[:,:,:3]
        v=cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype('f')
        if prev is not None:
            diff=abs(v-prev);measure.append((j,float(diff.mean()),float(np.mean(diff>42.)),float(np.mean(v<10))))
        prev=v
    worst=max(measure,key=lambda r:r[1]);black=max(measure,key=lambda r:r[3]);print('Mask',i,'peak change',worst,'darkest',black)
    assert worst[1]<16.,'abrupt switch in the near field'
    assert black[-1]<.36,'nose piece dominates both eyes'
print('Review the actual clearing motion and reverse seal.')
