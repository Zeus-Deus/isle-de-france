"""Foot clearance is recorded by the actual game, in cm relative to local
foot support. Loose dry sand should yield under a standing shoe, unlike stone.
Do not hide the foot by burying the body; constrain the minimum as well.
"""
from pathlib import Path
import sys,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='feet' and m['w']==1920 and m['body']
rows=list(csv.DictReader((p/'footing.csv').open()));assert len(rows)==2 and not any(float(r['swing']) or float(r['lift']) for r in rows)
contact=np.array([float(r['clearance'])for r in rows])*10.
print('Planted sole, support relative elevation (mm)',contact.round(2))
assert (contact< -3.1).all() and (contact> -7.5).all() and np.ptp(contact)<3.3,'no convincing give in soft sand at rest'
