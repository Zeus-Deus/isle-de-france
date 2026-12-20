"""The wrack line uses the same camera as the walk, with no simulation on warmup."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
s=root/'Source/Morne'
life=s/'StrandLife.cpp'
assert life.exists(), 'no resident under the strand curl in the player'
body=life.read_text();f=(s/'Fieldwork.cpp').read_text();walk=(s/'BeachWalker.cpp').read_text()
assert 'MountStrand(' in (s/'Spur.cpp').read_text()
for key in ('SM_SandRunner','SM_SandRefuge','M_SandRunner','IsRegistered()', 'DestroyComponent()',
            'SetEvaluateWorldPositionOffsetInRayTracing(true)','SetBoundsScale(',
            'GetVectorParameterValue(','SetVectorParameterValue(','FSandWatch::Clear(',
            'W.InFrame(','W.View.Vector()','LineTraceTestByChannel(','W.GetActorLocation()'):
    assert key in body,key
for key in ('Heave','Alert','Breath','Rake','Grip'):
    assert f'GetScalarParameterValue(TEXT("{key}")' in body and f'SetScalarParameterValue(TEXT("{key}")' in body
assert all(f'TEXT("Toe{i}")' in body for i in range(8))
assert body.index('Runner.Tick(')<body.index('W.InFrame(')<body.index('SandWatch.Tick(')
assert 'Remote.Awake' not in body and 'Covered()' not in body
assert 'if(!Rehearsal)Runner.Tick(' in body and '!W.Field->AtRest()' in body
assert 'TickStrand(' in walk and walk.index('TickStrand(')>walk.index('if(Launch) Launch->Pose(Dt)')
assert 'Recorder->Capturing()' in walk.split('Spur->TickStrand(')[1].split(';')[0]
assert 'AddStrandSight(' in f and 'Margin.Strand(' in f and 'StoreFile()' in f.split('Margin.Strand(')[1].split('return {};')[0]
for source in ('BeachRecorder.cpp','StreamWarmup.cpp'):
    assert 'PreviewStrand(' in (s/source).read_text()
assert 'expedition/sandrunner' in (root/'Tools/rebuild.py').read_text()
print('Strand sight, toe offsets, player camera, reticent note and warm-up bindings present.')
