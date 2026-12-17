"""A misspelled route used to fall through to the opening pose and produce
apparently valid proof for a view nobody actually saw. Keep that failure.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);log=(p.parent/(p.name+'.log')).read_text(errors='replace')
assert not (p/'take.json').exists() and 'unrecognized capture route' in log,'bad route accepted as a real camera'
assert int((p.parent/(p.name+'.rc')).read_text())!=0
print('Refused unknown director route before admitting a frame.')
