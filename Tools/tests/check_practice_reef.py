"""No world change, saved location or test-only control after initial deck state."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'BeachRecorder.cpp').read_text();g=(p/'Skiff.h').read_text()
assert 'RehearsePass' in a and 'RehearsePass' in g, 'no independent wet-ladder start'
line=next(i for i in a.splitlines() if 'Name==' in i and 'reeftrip' in i)
assert '!bBench' in line and '!Walker->Field->AllowSave' in line
for n in ('SurveyRelay.cpp','BeachWalker.cpp','Fieldwork.cpp','StreamWarmup.cpp'):
    code=(p/n).read_text();assert 'RehearsePass' not in code and 'reeftrip' not in code
s=a.split('if (Route==TEXT("reeftrip"))')[1].split('return;')[0]
assert 'Input(EKeys::E' in s and 'Input(EKeys::J' in s and 'Input(EKeys::N' in s and 'Input(EKeys::C' in s
assert 'Walker->' not in s and 'SetActor' not in s
print('Offshore setup isolated. On the clock: keyboard and mouse only.')
