"""Check the native consumer, not just the offline motion sampler. Play it too."""
from pathlib import Path

src=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(src/'Intake.cpp').read_text()
crew=(src/'IntakeCrew.cpp').read_text()
room=(src/'FreightWorks.cpp').read_text()
boat=(src/'Skiff.cpp').read_text()
assert 'SK_Iri' in crew and 'M_Iri' in crew and 'Rig_Iri' in crew, 'the fourth worker never enters the game'
assert sum(p.read_text().count('TEXT("SM_MarkedLoaf")') for p in src.glob('*.cpp'))==1
assert 'SM_MarkedLoaf' in room
assert 'Baker.Clear()' in crew and 'Baker.Dress(' in crew and 'IsRegistered()' in crew
draw=crew.split('void FIntakeCrew::DrawBaker(',1)[1].split('void FIntakeCrew::',1)[0]
for key in ('FIriTask::Sample(', 'Run.Oven.Phase()', 'Run.Clock()', 'FWorkSight::Guest(', 'FBakerLook::Focus(',
            'Baker.Bind', 'Baker.Apply(', 'GetComponentTransform()', 'Bread.SetWorldTransform('):
    assert key in draw,key
assert 'BoneSpaceTransforms' in crew and 'RefreshBoneTransforms()' in crew
prep=press.split('bool FSkiff::PrepareIntake(',1)[1].split('void FSkiff::ResetIntake(',1)[0]
assert prep.index('OpenRow(')<prep.index('Drying.Mount(')<prep.index('MountBaker(')
reset=press.split('void FSkiff::ResetIntake(',1)[1].split('void FSkiff::WarmIntake(',1)[0]
assert 'HideBaker(' in reset
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'DrawBaker(' in warm and 'StoryState(' not in warm and '97.92' in warm
pose=press.split('void FSkiff::IntakePose(',1)[1].split('void FSkiff::DescribeIntake(',1)[0]
assert pose.index('Knock.Tick(')<pose.index('OvenPose(')<pose.index('if(!Show)')
assert 'UseOven()' in boat.split('FString FSkiff::Use()',1)[1].split('FString FSkiff::Follow(',1)[0]
for key in ('Oven.Ask()', 'W.InFrame(', 'LineTraceTestByChannel(', 'FOvenSight::Reading(', 'FOvenSight::Address(',
            'GetComponentTransform()', 'BakerEyes()', 'FOvenSight::Imprint', 'oven_mark', 'oven_ready', 'oven_lift', 'oven_listening'):
    assert key in press,key
assert 'Oven' not in (src/'SurveyRelay.cpp').read_text(), 'relay bypasses the player eye'
print('Single mounted loaf, kitchen visibility, eyes, witness, warmup and player use wired. Inspect the live shift.')
