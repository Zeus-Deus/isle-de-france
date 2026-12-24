"""J in the shallows by the moored launch swims to her ladder and hands over to the walk."""
from pathlib import Path

src = Path(__file__).resolve().parents[2]/'Source/Morne'
skiff, swim = (src/'Skiff.cpp').read_text(), (src/'Snorkel.cpp').read_text()
follow = skiff.split('FString FSkiff::Follow(', 1)[1].split('FString FSkiff::Route(', 1)[0]
assert follow.index('ToLadder=true') < follow.index('return TEXT("shallow")') < follow.index('return TEXT("out_of_reach")'), 'refused before the way back is tried'
assert 'Target==TEXT("inland")) && !Swimmer.Equipped && Lead().AtBerth && !ClearDrop()' in follow
assert 'if(ToBoat || ToLadder)return TEXT("boat");' in skiff, 'J cannot be pressed again to let go'
assert 'ToLadder=FarSide=false;LookTime=0.;Crew.Cancel()' in skiff, 'Cancel leaves her pulling'
assert 'if(!Walk.IsNearlyZero(.09))ToRail=ToReef=ToLadder=false;' in swim, 'a hand on the stick must win'
assert 'if(ToLadder){ToLadder=false;ToBoat=true;OffHold=0.;}' in swim, 'left standing in the water'
walk = skiff.split('bool FSkiff::PilotOnFoot(', 1)[1].split('bool FSkiff::Step(', 1)[0]
assert 'FarSide=Behind(Point);' in follow and 'if(FarSide && Homing.Near(' in walk, 'walks into the far side of the hull'
assert 'if(!Here || (ToBoat && !Wade)' in swim and 'if(Wade){ToLadder=SwimLook=true;' in swim, 'stops where it gets deep'
for kept in ('SetActorLocation', 'Swimmer.X=', 'S.X='):
    assert kept not in swim.split('if(ToLadder)\n', 1)[1].split('if(ToRail || ToReef)', 1)[0], 'moved by hand'
print('J leads from the shallows to the ladder; any key takes over.')
