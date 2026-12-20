"""Check the native consumer, not just the authoring manifest or steering model."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
s=root/'Source/Morne'
reef=(s/'Reef.cpp').read_text();skiff=(s/'Skiff.cpp').read_text()
assert 'SM_Cleaner' in reef and 'M_Cleaner' in reef,'no live wrasse at the crown'
assert 'Cleaner->CreateDynamicMaterialInstance(0)' in reef
for name in ('Stroke','Effort'):
    assert f'GetScalarParameterValue(TEXT("{name}")' in reef
    assert f'SetScalarParameterValue(TEXT("{name}")' in reef
assert 'Cleaner->DestroyComponent()' in reef and 'Visitors.WithoutCleaner()' in reef
assert 'Cleaner->SetBoundsScale(1.5f)' in reef and 'Cleaner->SetEvaluateWorldPositionOffsetInRayTracing(true)' in reef
pose=reef.split('void FSkiff::ReefPose(')[1].split('bool FSkiff::RehearsePass')[0]
assert pose.count('Visitors.Tick(')==1 and pose.index('Visitors.Tick(')<pose.index('if(!Close && !AtReef)')
assert 'Remote.Awake' not in pose,'a stationary diver must not stop the visit'
walk=(s/'BeachWalker.cpp').read_text().split('void ABeachWalker::Tick(')[1].split('\n}')[0]
assert 'bool Rehearsal=false;' in (s/'BeachWalker.h').read_text()
assert walk.index('\n    Rehearsal=StreamMix && !StreamArmed;')<walk.index('PrepareStream();')<walk.index('Launch->Pose(')
assert walk.count('Rehearsal=')==1 and 'TickRail(Dt,Rehearsal ||' in walk
assert 'StreamArmed' not in pose and 'const bool Preview=W.Rehearsal || (W.Recorder && !W.Recorder->Capturing());' in pose
assert 'Visitors.Tick(Chart,Preview?0.:Dt,' in pose and '!Preview && Swimmer.Active && Swimmer.Wet' in pose
assert 'Cleaner->SetWorldLocationAndRotation(' in pose and 'Cleaner->SetHiddenInGame(!Close)' in pose
assert 'WarmCleaner(' in skiff and 'DescribeReef(Out);' in skiff
watch=reef.split('void FSkiff::DescribeReef(')[1].split('\n}')[0]
for fragment in ('!Swimmer.Wet','W.Eye','W.View','W.InFrame(Point)','Garden.ClearView','bHiddenInGame','GetComponentLocation','LineTraceTestByChannel','cleaner_wrasse','surgeonfish'):
    assert fragment in watch,fragment
assert 'Station.Age' not in watch and 'Station.Berth' not in watch
build=(root/'Tools/rebuild.py').read_text()
for tag in ('expedition/cleaner','tests/check_cleaner_assets','tests/check_cleaner_player'):
    assert tag in build,tag
print('A live cleaner holds no other swimmer hostage. Off-clock prewarm and eye-limited observation wired.')
