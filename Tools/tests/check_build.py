"""Check actual authored scene, tests and public code for accidentally packaged source assets."""
from pathlib import Path
import sys,json,re
p=Path(sys.argv[1]);assert (p/'Morne.sh').is_file(), 'missing native launcher'
assert (p/'Morne/Binaries/Linux/Morne').stat().st_size>100_000_000
paths=[f.relative_to(p) for f in p.rglob('*') if f.is_file()]
assert any(s.suffix=='.pak' for s in paths) and any(s.suffix=='.ucas' for s in paths)
assert not any(f.suffix in {'.cpp','.py','.dbg','.pdb','.debug','.sym'} and 'Engine' not in f.parts for f in paths)
assert all((p/q).is_file() for q in ('CREDITS.md','Notices/WorldDEM-30-Licence.txt','Notices/massif.md','Notices/stride.md','Notices/wrack.md','Notices/filao.md','PLAY.md'))
assert not any('MorneWorkshop' in str(q) or 'ModelContextProtocol' in str(q) or 'EditorToolset' in str(q) for q in paths)
print('Native launcher, game ELF, notices, compressed game packages present;',len(paths),'files',sum((p/f).stat().st_size for f in paths),'bytes')
