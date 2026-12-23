"""The opt-in fit trace must observe the player, never supply a pose.
Run check_shift_trace.py on the resulting file to test the actual values.
"""
from pathlib import Path
import sys

source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'Source/Morne'
owner=(source/'IntakeCrew.cpp').read_text()
assert 'MorneTraceShift' in owner, 'there is no readback of the installed shift'
assert '#if WITH_EDITOR' in owner and 'FILEWRITE_NoReplaceExisting' in owner
assert 'ProjectSavedDir()' in owner and 'FILEWRITE_Append' not in owner
body=owner.split('void FIntakeCrew::Draw(',1)[1].split('FVector FIntakeCrew::Eyes(',1)[0]
apply=owner.split('void FIntakeCrew::FWorker::Apply(',1)[1].split('bool FIntakeCrew::Mount(',1)[0]
assert apply.index('Figure->SetWorldTransform(')<apply.index('BoneSpaceTransforms')<apply.index('SetRotation(')<apply.index('RefreshBoneTransforms(')
assert body.index('Worker.Apply(')<body.index('Tool->SetWorldTransform(')<body.index('RecordFit(')
assert 'Nearby && Dt>0.' in body
readback=owner.split('void FIntakeCrew::RecordFit(',1)[1].split('#endif',1)[0]
for key in ['GetComponentSpaceTransforms()', 'GetComponentTransform()', 'GetRelativeTransform(Frame)',
            'bHiddenInGame','Serialize(', 'Run.Clock()', 'Samples>=', 'Run.Manifest()', 'Run.Ledger.Meter.Elapsed()']:
    assert key in readback,key
for key in ['SetWorld','GetCommandLine','W.Field','P.Turn','BoneSpaceTransforms','GetWorld()->','SetHidden','Run.Tick(','Run.Ledger.Say(']:
    assert key not in readback,key
assert 'MorneTraceShift' not in (source/'SurveyRelay.cpp').read_text()
print('Editor-only transform readback after all prop and pose writes; no control path or prewarm.')
