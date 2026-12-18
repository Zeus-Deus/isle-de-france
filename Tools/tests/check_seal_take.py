"""The glass has to seal on dry air, not after a deep breath of seawater."""
from pathlib import Path
import sys,csv,numpy as np,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
g,d=[list(csv.DictReader((p/(s+'.csv')).open()))for s in ('gate','dive')];assert len(g)==len(d)==m['frames'] and m['route']=='tideline'
mask=np.asarray([float(q['mask'])for q in g]);wet=np.asarray([int(r['wet'])for r in d],bool)
assert np.count_nonzero(mask==1.)>fps*35 and np.max(mask[wet])==0., 'crossed into water with the mask still on the brow'
edge=np.flatnonzero(wet[1:]&~wet[:-1])[-1]+1;leave=np.flatnonzero(np.diff(mask)<-.001)
assert abs(leave[-1]-leave[0]+1-len(leave))<1 and np.any((mask>.1)&(mask<.9))
assert np.all((mask[leave]>0.)&~wet[leave]) and 0<edge-leave[-1]<fps*2.5
assert not any(r['stand']=='1' for r in g if float(r['mask'])<.999)
print('Return mask seated',edge-leave[-1]-1,'frames before submergence; complete dry lift and seal.')
