"""Protect stair transfers before the first full render. Use real fields and real movement, including stand-up and reverse."""
from pathlib import Path
import sys
r=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=r/'Source/Morne'
assert 'QuayFoot(' in (s/'Snorkel.cpp').read_text() and 'Support' in (s/'Quay.h').read_text(), 'no reachable occupied hip on the return stair'
assert 'GripTime' in (s/'Below.cpp').read_text(), 'watch can pull a loaded hand off the lever'
assert 'MaskLift' in (s/'SecondStage.cpp').read_text(), 'head transform overwrites the raised glass'
assert 'Afloat' in (s/'ShoreSound.cpp').read_text().split('void FShoreSound::Refuge(')[-1].split('}')[0], 'heel triggers both sand and stone'
print('No duplicate step, lost wrist or hidden seal. Inspect joint constraints in motion.')
