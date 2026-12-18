"""Unbound bay skins must leave GPU memory before players are admitted."""
from pathlib import Path
import sys,csv
file=Path(sys.argv[1]);q=list(csv.DictReader(file.open()));assert len(q)>50
unused={i['Name']:float(i['Size (MBs)'])for i in q}
assert 'SM_Contact' in unused and unused['SM_Contact']>10.,'expected retained walking surface'
retired={k:unused[k] for k in ('SM_Beach','SM_Sea','SM_SeaBay','SM_SeaCrossing','SM_Swell') if k in unused}
print(len(q),'unreferenced always-resident LODs, MiB',round(sum(float(i['Size (MBs)'])for i in q),3),'retired',retired)
assert not retired, 'old ground or water still consumes ray budgets after the skinned handoff'
