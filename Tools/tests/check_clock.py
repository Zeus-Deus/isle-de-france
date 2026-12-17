"""Check every frame of a fixed-step GI bake, including first rendered clock."""
from pathlib import Path
import sys,json,csv
for name in sys.argv[1:]:
    p=Path(name);meta=json.loads((p/'take.json').read_text()); assert not meta['bench']
    rows=list(csv.DictReader((p/'route.csv').open()));assert len(rows)==meta['frames']
    for i,r in enumerate(rows):
        expected=(meta['warm']+i+1)/meta['rate']
        assert abs(float(r['world'])-expected)<.00015,(i,expected,r['world'])
    print(p.name,'exact warm and fixed step',len(rows))
