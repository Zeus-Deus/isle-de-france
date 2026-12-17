"""With and without the host-visible small BAR. A failed allocation in
an otherwise complete stock take excludes it from presentation but still
allows this diagnostic check of registered controls and scene exposure."""
from pathlib import Path
import sys, json, cv2, csv, numpy as np
from importlib.util import spec_from_file_location, module_from_spec
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m==n and m['w']==1920 and m['route']=='water' and m['working_hdr'] and m['packaged']
for src in (p,q):assert (src.parent/(src.name+'.rc')).read_text().strip()=='0'
a,b=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert all(a[k]==b[k]for k in a if k!='real_ms')
th=(p.parent/(p.name+'.log')).read_text(errors='replace');assert 'Out of memory on Vulkan; MemoryTypeIndex=5' in th
x,y=[cv2.imread(str(path/'view_00000.png')).astype('f') for path in(p,q)]
d=np.abs(x-y)
mod=spec_from_file_location('linear',Path(__file__).resolve().parents[1]/'editor/linear.py');linear=module_from_spec(mod);mod.loader.exec_module(linear)
x,y=[linear.scene(path)[0] for path in (p,q)];l=np.log2((x+1.)/(y+1.));dl=np.abs(l)
print('Device aperture comparison: pixel delta mean / P95 / P99, linear EV abs median/P95:',np.round([d.mean(),*np.percentile(d,[95,99]),*np.percentile(dl,[50,95])],4))
assert d.mean()<1.9 and np.percentile(d,99)<12 and np.median(dl)<.031 and np.percentile(dl,95)<.20
