"""Check half-float scene A/Bs. Exposure doesn't belong in lighting comparisons."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:3]); assert all((f/'linear.jsonl').is_file() for f in (p,q)),'missing matched linear GI captures'
metadata=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert [j['global_illumination'] for j in metadata]==[1,0]
assert metadata[0]['route']==metadata[1]['route']
import csv
poses=[next(csv.DictReader((f/'route.csv').open())) for f in (p,q)]
for k in 'eyex eyey eyez yaw pitch roll sun world'.split(): assert poses[0][k]==poses[1][k],(k,poses)
img=[scene(f)[0] for f in (p,q)]
luma=[np.dot(x,[.212639,.715169,.072192]) for x in img];a,b=luma
start=int(.54*a.shape[0]);v=a[start:];w=b[start:];diff=v-w
assert np.isfinite(v).all() and np.mean(np.abs(diff))>2 and np.mean(v>0)>.8
print(metadata[0]['route'],'Lower field: median linear Y GI vs noGI',np.median(v),np.median(w),'p10',np.percentile(v,10),np.percentile(w,10),'mean absolute delta',np.mean(np.abs(diff)))
