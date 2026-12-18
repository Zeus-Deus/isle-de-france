"""Readability of the view during the first rest, looking down the real line."""
from pathlib import Path
import sys,json,numpy as np
from PIL import Image
from csv import DictReader
p=Path(sys.argv[1]);q=list(DictReader((p/'route.csv').open()));m=json.loads((p/'take.json').read_text());assert m['route']=='notch'
measure=[]
for j in range(len(q)):
    if float(q[j]['pitch'])>-59:continue
    rgb=np.array(Image.open(p/f'view_{j:05d}.png').convert('RGB').resize((240,135)),dtype=float)
    r,g,b=rgb.transpose(2,0,1);sleeve=(b>r*1.03)&(g>r*1.02)&(r>15)
    measure.append([j,sleeve.mean(),(rgb.mean(-1)<40).mean(),rgb[32:105,51:180].std()])
a=np.array(measure);assert len(a)>40
print('Downward frames',len(a),'p50/p95 cool fabric-like / shadow / detail',np.round(np.percentile(a[:,1:],[50,95],axis=0),3))
assert np.median(a[:,1])<.37 and np.percentile(a[:,1],95)<.57,'sleeve across view'
assert np.median(a[:,2])<.41 and np.median(a[:,3])>27,'the descent is hidden'
