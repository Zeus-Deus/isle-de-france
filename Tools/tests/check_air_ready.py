"""Arrival is the first low seaward view of the grove. A shader job can be
queued as the render thread catches up during synchronous readback. A clean
initial query or a drained final frame cannot certify that interval."""
from pathlib import Path
import sys,json,csv
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'route.csv').open()));m=json.loads((p/'take.json').read_text())
assert m['frames']==len(q) and m['route']=='downwind' and m['warm']>=136
rows=[r for r in q if -6500.<float(r['y'])<-1200. and float(r['z'])<1600.]
assert len(rows)>2*m['rate'] and min(abs(float(r['y'])+4280.)for r in rows)<65
bad=[int(r['frame'])for r in q if int(r['pending'])]
print('Low seaward approach',len(rows),'draws; pending frames',len(bad),bad[:15]);assert not bad,'late work during glide'
s=(p.parent/(p.name+'.stdout')).read_text(errors='replace');begin=s.index('TAKE start warm=')
assert 'LEMURIA off-clock landfall' in s[:begin] and 'LEMURIA late work' not in s[begin:]
assert 'LEMURIA on sand:' in s[begin:] and 'LogExit: Exiting.' in s[begin:]
