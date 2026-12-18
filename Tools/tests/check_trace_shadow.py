"""Keep the split-surface shadow control local to a private walk. No published cheat."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
r=(p/'BeachRecorder.cpp').read_text();assert 'MorneTraceCrown' in r,'no isolated upper-shadow control'
line=next(x for x in r.splitlines() if 'MorneTraceCrown' in x)
assert 'firstswim' in line and '!bBench' in line and '!Walker->Field->AllowSave' in line
assert 'MorneTraceCrown' not in (p/'BeachWalker.cpp').read_text()+(p/'SurveyRelay.cpp').read_text()
print('Private non-saving crown projection diagnostic only.')
