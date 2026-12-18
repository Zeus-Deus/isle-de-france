"""Transfer hazard probe; starts at the berth and pauses ordinary motion on each side of each change."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
a=(p/'Source/Morne/BeachRecorder.cpp').read_text();assert 'tideline' in a,'no save-free withdrawal proof'
b=a[a.index('void FBeachRecorder::Drive('):a.index('bool FBeachRecorder::Camera(')];s=b[b.index('if(Route==TEXT("tideline"))'):].split('return;')[0]
assert all(x in s for x in ('EKeys::J','EKeys::E','EKeys::N','EKeys::Q','EKeys::LeftShift','Input('))
assert not any(x in s for x in ['Rehearse','SetActor','W.Aim','Place(','->Step(','->Use(','->Follow(','->Swimmer'])
assert 'if(!Walker->Launch->RehearseCourt())' in a and 'gate.csv' in a
print('Save-free take, event driven, no camera or interaction shortcut on clock. Require live browser continuity separately.')
