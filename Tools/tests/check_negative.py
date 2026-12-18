"""The film gate sees the survey, not the alignment wires in the eyepiece."""
from pathlib import Path
import sys,numpy as np,json,csv
from PIL import Image
p=Path(sys.argv[1]);q=json.loads((p/'take.json').read_text()); assert q['route']=='clearing' and q['pending']==0 and q['hw_lumen']
shot=282;s=list(csv.DictReader((p/'sighting.csv').open()))[shot];assert int(s['lens'])==1 and float(s['opening'])>.88
v=np.asarray(Image.open(p/('view_%05d.png'%shot)).convert('RGB').resize((1600,900))).astype(float)
region=v[283:647,527:1073];light=region.mean(-1);dark=(light<68.).mean();print('Underexposed wire pixels on the negative',np.sum(light<68.));assert dark<.00005,'eyepiece alignment wires in the print'
assert q.get('film_gate')==1 and np.median(v[:34,:46])>68. and np.median(v[-34:,-46:])>68.,'no clean exposure'
