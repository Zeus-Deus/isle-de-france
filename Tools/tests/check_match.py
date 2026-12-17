"""Track matched Unreal pre-tonemap probes and a stable comparison time, including motion."""
from pathlib import Path
import sys,json,csv
left,right=map(Path,sys.argv[1:]);m=[json.loads((x/'take.json').read_text()) for x in (left,right)]
assert m[0]['warm']==m[1]['warm']
for key in ('map','route','w','h','rate','warm','frames','ray_tracing','screen','body'):assert m[0][key]==m[1][key]
a,b=[list(csv.DictReader((x/'route.csv').open())) for x in (left,right)]
assert len(a)==len(b) and a
for l,r in zip(a,b):
    for key in ('x','y','eyex','eyey','eyez','yaw','pitch','roll','sun','world'):
        assert l[key]==r[key],(key,l[key],r[key])
print('Matched optics, transforms, solar angle, warmup and game clock:',len(a))
