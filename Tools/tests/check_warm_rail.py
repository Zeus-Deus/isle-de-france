"""A closed palm is not an open hand shader. Every light path must draw before admission."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne';code=(s/'Skiff.cpp').read_text();p=code.split('if(SeaCheck>0)')[-1].split('if(On())Body')[0]
assert 'Sleeve(' in p and 'T.Arms[I].Palm' in p,'open grip, signed wrist and both sleeves never actually warm on the launch'
assert 'Rail[I]' in p and 'HelmHand' in p
assert 'ApproachViews' in p and 'Heading' in p,'no reciprocal under-way views before draw admission'
assert 'Launch->Prewarm(' in (s/'StreamWarmup.cpp').read_text() and 'Launch->Prewarm(' in (s/'BeachRecorder.cpp').read_text()
print('Open and closed reach stages requested before both readiness gates.')
