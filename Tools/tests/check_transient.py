"""Hardware allocation choices should be recorded, not just inferred from
an absence of warnings. A direct, new-device launch must read them back.
"""
from pathlib import Path
import sys,json
for a in sys.argv[1:]:
 p=Path(a);r=json.loads((p/'take.json').read_text());print('UE device transient block KB:',r.get('bar_kb'))
 assert r.get('bar_kb')==1024 and r['ray_tracing'] and r['hw_lumen']
