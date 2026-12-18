"""The glass travels independently of the face seal. Keep both crossings visible."""
from pathlib import Path
import sys,csv,json,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate'];assert m['route']=='tideline' and fps==24
rows=list(csv.DictReader((p/'dive.csv').open()));g=list(csv.DictReader((p/'gate.csv').open()));assert len(rows)==len(g)==m['frames']
wet=np.array([v['wet']=='1' for v in rows]);edges=np.flatnonzero(wet[1:]!=wet[:-1])+1
assert len(edges)==4;cv2.setNumThreads(1)
for i in edges[1:3]:
    prev=None;measure=[]
    for j in range(i-15,i+13):
        assert g[j]['inside']=='1' and float(g[j]['x'])>72.
        x=np.memmap(p/('view_%05d.bgra'%j),'u1','r',shape=(m['h'],m['w'],4))[:,:,:3]
        v=cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype('f')
        if prev is not None:
            diff=abs(v-prev);measure.append((j,float(diff.mean()),float(np.mean(diff>42.)),float(np.mean(v<10))))
        prev=v
    worst=max(measure,key=lambda r:r[1]);area=max(measure,key=lambda r:r[2])
    print('Pool crossing',i,'largest difference',worst,'greatest area',area)
    assert worst[1]<16. and area[2]<.105,'flash on crossing the pool, separate from the seal'
print('No single-frame switch in the sheltered water. Inspect both transitions at normal speed.')
