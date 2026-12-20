"""A visitor shouldn't hear a jet or call on somebody after leaving.
Check the engine boundary separately from the isolated stereo synthesis.
"""
from pathlib import Path
s=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(s/'Intake.cpp').read_text();stream=(s/'Snorkel.cpp').read_text()
gate=press.split('void FSkiff::IntakePose(double Dt)',1)[1].split('void FSkiff::DescribeIntake',1)[0]
assert 'Intake.Aim(16.' in gate or 'Intake.Silence()' in gate,'exiting mid-flow can leave the feed running over the beach'
assert '#include "Fieldwork.h"' in stream and 'W.Field->StoryState()' in stream
assert 'Workers.Hide()' in press and 'Set->Workers.Release()' in press
assert 'if(!Show)' in gate and 'Works->Display(Show)' in gate
assert gate.index('Knock.Tick(')<gate.rindex('if(!Show)')<gate.index('Works->Workers.Draw(')
worker=(s/'IntakeCrew.cpp').read_text()
for key in ('GetSkeleton()', 'SetCollisionEnabled(', 'SetHiddenInGame(true)', 'GetMaterial(', 'GetScalarParameterValue(', 'GetComponentSpaceTransforms()', 'FGlance::Measure(', 'FGlance::Carrier(', 'Event.Bell', 'Tools[', 'Prop['):
    assert key in worker,key
assert 'FMath::FRand' not in worker and 'GetWorld()->GetTimeSeconds' not in worker
print('Shift offscreen; representation, sound and social contact are local.')
