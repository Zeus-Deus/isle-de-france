"""City walks start from one fixed, non-saving pose. After that: keys and mouse only."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'BeachRecorder.cpp').read_text();g=(p/'Skiff.h').read_text()
assert 'RehearseCity(' in a and 'RehearseCity(' in g,'no way to film the inhabited street'
line=next(i for i in a.splitlines() if 'Name==' in i and 'TEXT("glassrow")' in i)
assert '!bBench' in line and '!Walker->Field->AllowSave' in line and 'TEXT("street")' in line
assert 'TEXT("market")' in line,'the walk still ends before the market'
assert 'TEXT("stall")' in line,'nobody stops at the fruit counter'
assert 'TEXT("lane")' in line,'the staff side was never walked'
for n in ('SurveyRelay.cpp','BeachWalker.cpp','Fieldwork.cpp','StreamWarmup.cpp'):
    assert 'RehearseCity' not in (p/n).read_text(),n
s=a.split('void FBeachRecorder::VisitCity(')[1].split('\n}\n')[0]
assert 'EKeys::W' in s and 'EKeys::E' in s and 'EKeys::MouseX' in s and 'EKeys::MouseY' in s
for bad in ('SetActor','Launch->','Aim.Yaw=','Aim.Pitch=','Aim=','StoryState'):assert bad not in s,bad
print('City walks: isolated start, then ordinary keyboard and mouse input.')
