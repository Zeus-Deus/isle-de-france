"""One fixed submerged hold. A diagnostic exercise only, never a playable shortcut."""
from pathlib import Path
import sys
code=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
w=(code/'BeachRecorder.cpp').read_text();debug='TEXT("shoalstudy")'
assert debug in w,'no locked reef visibility trial'
line=next(i for i in w.splitlines() if 'Name==' in i and debug in i)
assert '!bBench' in line and '!Walker->Field->AllowSave' in line
assert 'RehearseReef(' in w and 'life.csv' in w
for k in ('SurveyRelay.cpp','BeachWalker.cpp','Fieldwork.cpp','StreamWarmup.cpp'):
 s=(code/k).read_text();assert 'RehearseReef(' not in s and debug not in s,k
print('Reef hold isolated to a non-saving recorder, not a control action.')
