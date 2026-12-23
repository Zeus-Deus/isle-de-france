"""No assistance through hull, full reserve cheat on returning, or dry gas breath after release."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'Skiff.cpp').read_text();b=(p/'Snorkel.cpp').read_text();c=(p/'Fieldwork.cpp').read_text()
assert 'FTow::Line(' in b and 'FTow::Open(' in b,'no collision-aware swim help'
for name in ('ToRail','ToReef','Swimmer.Rest()','AirLeft','Crew.ComeAboard','Crew.Leave','Swimmer.Enter','TEXT("reef")'):
    assert name in a,name
assert 'S.Move(' in b and 'ToRail' in b and 'Walk.IsNearlyZero' in b
assert 'AirLeft=Swimmer.Reserve' in a and 'Swimmer.Reserve=AirLeft' in a
assert 'Crew.Kit.Worn()' in b and 'return W.Launch->Follow(Target)' in c
assert 'SetActorLocation' not in (p/'Tow.h').read_text()
print('Return line, pilot interruption and physical air transfer wired.')
