"""Acknowledge every valid route explicitly; don't accidentally create a
spurious review of a guessed fallback. Ensure summary error matches log."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());name=m['route'];assert name in 'walk back reverse feet water line wash floor coral north south roots crown basalt valley shade detail sun shore trail sundial promenade wade emerge ramble guide handover input relight switch exposure custom inspect archive notch clearing downwind coasting firstswim shoalstudy fitting reeftrip tideline'.split()
assert (p.parent/(p.name+'.rc')).read_text().strip()=='0'
print('Recognized take',name)
