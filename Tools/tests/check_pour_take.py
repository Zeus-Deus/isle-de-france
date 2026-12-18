"""The pale threads beyond the first stop must not flash on like a light from the gallery."""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());h,w=m['h'],m['w'];cv2.setNumThreads(1)
assert m['route']=='tideline' and m['rate']==24
rows=list(csv.DictReader((p/'gate.csv').open()));assert len(rows)==m['frames']
ids=[i for i,q in enumerate(rows) if q['back']=='1' and 2.8<float(q['x'])<7.4 and abs(float(q['y']))<.85]
assert len(ids)>72 and np.all(np.diff(ids)==1)
levels=[]
for i in ids:
    raw=np.memmap(p/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))
    rgb=raw[round(.195*h):round(.857*h),round(.156*w):round(.844*w),:3]
    y=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY)
    levels.append([np.mean(y>240),np.mean(rgb[:,:,:2].min(axis=2)>245),np.percentile(y,98)-np.percentile(y,30),np.median(y)])
a=np.array(levels);j=np.argmax(a[:,1]);rise=np.abs(np.diff(a[:,1]));k=np.argmax(rise)+1
print('From the first lock',len(ids),'views; peak white and cyan area',a[:,0].max(),a[j,1],'at',ids[j], 'largest bright step',rise.max(),'at',ids[k], 'contrast',np.median(a[:,2]))
assert np.max(a[:,0])<.005 and a[j,1]<.006 and rise.max()<.0025,'clipped plume or sudden appearance through the opening'
assert np.median(a[:,2])>74 and np.min(a[:,3])>36,'lost the opening into daylight'
