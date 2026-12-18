"""Read the sand from the offshore side before the watch can provide contrast."""
from pathlib import Path
import sys,json,csv,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());h,w=m['h'],m['w'];cv2.setNumThreads(1)
assert m['route']=='tideline' and not m['pending']
def rows(name):
    with (p/(name+'.csv')).open()as f:data=list(csv.DictReader(f))
    assert len(data)==m['frames'] and all(i==int(q['frame'])for i,q in enumerate(data));return data
levels=[]
for i,(g,u) in enumerate(zip(rows('gate'),rows('gauge'))):
    if g['stage']!='0' or not -16.7<float(g['x'])< -15.85 or float(u['read'])>.02:continue
    raw=np.memmap(p/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))
    region=raw[int(.12*h):int(.66*h),int(.055*w):int(.94*w),:3]
    y=cv2.cvtColor(region,cv2.COLOR_BGR2GRAY)
    lo,hi=np.percentile(y,[7,93]);levels.append((hi-lo,lo,hi,np.mean(y>240)))
assert len(levels)>m['rate']*1.35
v=np.asarray(levels);contrast,low,high,_=np.median(v,axis=0)
print('Without the raised watch',len(v),'near-fall views; contrast, shadows, highlights, max white area',contrast,low,high,v[:,3].max())
assert 52.<contrast<123. and 30.<low<89. and 110.<high<191.,'sediment lost against the shelf or lit like a sheet'
assert v[:,3].max()<.004,'clipped plate at the shelf'
