"""Both foot banks inherit actual support classifications, not just camera
height. A moving or submerged shoe cannot carry a clump off the ground.
"""
from pathlib import Path
import sys,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());leg=list(csv.DictReader((p/'footing.csv').open()));assert 'seated' in leg[0] and 'soft' in leg[0] and m.get('banks')==1,'no support classification for moving feet'
assert m['frames']*2==len(leg)
seat=np.array([float(r['seated'])for r in leg]);soft=np.array([int(r['soft'])for r in leg]);lift=np.array([float(r['lift'])for r in leg]);z=np.array([float(r['z'])for r in leg]);clearance=np.array([float(r['clearance'])for r in leg]);swing=np.array([float(r['swing'])for r in leg]);gate=((z-clearance)>=12)&(swing==0)&(soft==1)
print('Seats full / support / airborne / hard / underwater',np.sum(seat>.9),np.sum(gate),np.sum(lift>.45),np.sum(soft==0),np.sum(z<0))
assert np.isfinite(seat).all() and (seat>=0).all() and (seat<=1).all()
assert not np.any((seat>0)&((lift>.45)|(soft==0)|(z-clearance<=2.8)))
if m['route'] in ('input','ramble','guide','trail'):
    assert np.sum(lift>2)>16 and gate.sum()>40 and np.mean(seat[gate]>.9)>.75
    assert np.percentile(clearance[gate],50)<-.23
if m['route']=='wade':assert np.max(seat)==0.
