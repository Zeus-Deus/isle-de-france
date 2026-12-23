"""Keep the opt-in bakery witness off the gameplay and preview control paths."""
from pathlib import Path

src=Path(__file__).resolve().parents[2]/'Source/Morne'
owner=(src/'IntakeCrew.cpp').read_text()
assert 'MorneTraceWindow' in owner, 'no readback of the fitted fourth worker or the served round'
body=owner.split('void FIntakeCrew::DrawBaker(',1)[1].split('void FIntakeCrew::',1)[0]
assert body.index('Baker.Apply(')<body.index('Bread.SetWorldTransform(')<body.index('RecordWindow(')
start=body.split('RecordWindow(',1)[0].split('#if WITH_EDITOR')[-1]
assert 'Dt>0.' in start and 'BakerShown' in start and 'TraceWindow' in start
readback=owner.split('void FIntakeCrew::RecordWindow(',1)[1].split('#endif',1)[0]
for key in ('GetComponentSpaceTransforms()', 'GetComponentTransform()', 'Bread.GetComponentTransform()',
            'GetRelativeTransform(Frame)', 'Serialize(', 'ProjectSavedDir()', 'Window.fit',
            'FILEWRITE_NoReplaceExisting', 'Run.Clock()', 'Run.Oven.Invited()', 'Run.Oven.Phase()',
            'Listening()', 'Run.Oven.Checks()', 'WindowSamples>=', 'IsError()'):
    assert key in readback,key
for key in ('SetWorld','GetCommandLine','W.Field','P.Turn','BoneSpaceTransforms','GetWorld()->',
            'SetHidden','Run.Tick(','Run.Oven.Ask(', 'FILEWRITE_Append'):
    assert key not in readback,key
assert 'MorneTraceWindow' not in (src/'SurveyRelay.cpp').read_text()
print('Editor-only bakery readback follows the bread and the fitted bones. Check a played turn with check_oven_trace.py.')
