"""Detect foreshore proxy hovering from the native physics query in a take."""
from pathlib import Path
import sys,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import sand
rows=list(csv.DictReader((Path(sys.argv[1])/'route.csv').open()))
error=np.array([float(r['z'])-100*sand(float(r['x'])*.01,float(r['y'])*.01) for r in rows])
print('Sand contact error (centimetres, excludes microrelief)',np.percentile(np.abs(error),[50,95,100]))
assert abs(error).max()<2.6,'collision differs from beach by more than the cut depth of an old footprint'
