"""Mechanical contract for the development player. Exercise live with the SDK too."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';code=(s/'SurveyRelay.cpp').read_text();catalog,step=code.split('virtual FEvent Act(')
for name in ('dive','rise','lamp','gauge'):
    assert 'TEXT("'+name+'")' in catalog and 'TEXT("'+name+'")' in step,'missing submerged action '+name
assert 'W.Launch->Swimming()' in step and 'W.Launch->HasTools()' in step
assert 'Keys::Low' in step and 'Keys::Secondary' in step and 'Keys::Focus' in step and 'ToggleTorch()' in step
assert 'Until' in step and 'void Cancel()' in step and 'W.Launch->Suspend()' in step
assert 'EKeys::SpaceBar' in step and 'EKeys::Q' in step
assert 'SetActorLocation' not in code and 'Swimmer.Z' not in code and 'SetActorTransform' not in code
print('Submerged movements share the bounded input and release path. Test live denials, depth, air, lamp and handback.')
