"""Check both crest crossings. Large pupil flashes cannot be diagnosed from the reserve or crest tests."""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
p=Path(sys.argv[1]);info=json.loads((p/'take.json').read_text());h,w=info['h'],info['w']
assert info['route']=='tideline' and info['rate']==24
rows=list(csv.DictReader((p/'dive.csv').open()));assert len(rows)==info['frames']
wet=np.array([i['wet']=='1' for i in rows]);edges=np.flatnonzero(wet[1:]!=wet[:-1])+1
assert len(edges)==4;cv2.setNumThreads(1)
for edge in edges[[0,-1]]:
    prev=None;deltas=[]
    for i in range(edge-8,edge+8):
        raw=np.memmap(p/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))[:,:,:3]
        l=cv2.cvtColor(raw,cv2.COLOR_BGR2GRAY).astype('f')
        assert l.std()>8. and 12.<l.mean()<211.
        if prev is not None:
            delta=np.abs(l-prev);deltas.append((i,delta.mean(),(delta>82).mean()))
        prev=l
    worst=max(deltas,key=lambda q:q[2]);print('Surface',edge,'large jump at',worst[0],round(100*worst[2],2),'% above 82; peak MAD',round(max(q[1] for q in deltas),2))
    assert worst[2]<.13,'instant exposure band on the waterline'
    assert max(q[1]for q in deltas)<36.5,'abrupt change entering or leaving the sea'
print('Review actual moving water and hands at both sides of the break.')
