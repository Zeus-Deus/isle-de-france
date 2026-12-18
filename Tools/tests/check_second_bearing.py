"""One local channel with five physically different states. Don't conflate sounder depth with head."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';crew=(s/'Crew.h').read_text();passage=(s/'Passage.h').read_text();skiff=(s/'Skiff.cpp').read_text()
assert 'Pass.Sound('in skiff,'no second bearing at the cut'
assert 'Crew.Bearing' in skiff[skiff.index('FString FSkiff::Follow'):skiff.index('FString FSkiff::Route')]
assert 'Crew.Pass.Sounding'in skiff and 'TEXT("sounding")'in skiff and 'Crew.Pass.Station(' in skiff
assert 'if(Draw==1. && HasPair)Bearing=true;' in crew
assert 'Follow(H,true)'in passage and not any(k in passage for k in ['H.X=FWeir','H.Y=FWeir','SetActorLocation','H.Yaw='])
assert '17.'in passage and 'Sounding=false' in passage
print('Second leg from the charted cut, distinct from the cleaning station; verify with the actual wheel and sounder.')
