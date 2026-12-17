"""Validate loaded populations, not just files or generated transform counts."""
import sys,json
from pathlib import Path
p=Path(sys.argv[1]);assert p.is_file(),'no saved level read-back'
d=json.loads(p.read_bytes());n=d['counts'];assert d['map'].endswith('WestShore.WestShore')
for prefix in sys.argv[2:]:
    assert sum(count for key,count in n.items() if key.startswith(prefix))>0, prefix
print('Scene populations:',sum(n.values()),'instances in',len(n),'types')
