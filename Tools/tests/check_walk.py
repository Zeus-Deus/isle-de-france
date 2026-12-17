"""Admission for a movement run driven through the actual player controller key path."""
from pathlib import Path
import sys,json,math,csv
p=Path(sys.argv[1])
assert (p/'route.csv').exists(),'no gameplay path'
rows=list(csv.DictReader((p/'route.csv').open()))
assert len(rows)>=120
assert all(row['driver']=='input' and int(row['pending'])==0 for row in rows)
assert {r['key'] for r in rows}>={'W','A','S','D','C','Idle'}
pos=[(float(r['x']),float(r['y'])) for r in rows];np=len(pos)
assert max(math.dist(pos[0],x) for x in pos)>230,'failed to move'
assert max(float(r['pitch']) for r in rows)>6 and min(float(r['pitch']) for r in rows)<-76
assert max(abs(float(r['yaw'])-float(rows[0]['yaw'])) for r in rows)>150
assert min(float(r['height']) for r in rows)<113 and max(float(r['height']) for r in rows)>153
assert math.dist(pos[-10],pos[-1])<2
assert len({r['steps'] for r in rows})>=6
print('Accepted WASD, turn, down, crouch, movement and settle from real game. Frames:',np)
