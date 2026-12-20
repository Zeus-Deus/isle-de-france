"""The watch uses the real gate transform and player eye, not a bespoke stop or camera."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
s=root/'Source/Morne'
spur=(s/'Spur.cpp').read_text();f=(s/'Fieldwork.cpp').read_text();walk=(s/'BeachWalker.cpp').read_text()
assert 'SM_FieldGate' in spur and 'MountRail(' in spur,'no actual gate instance'
q=(s/'RailLife.cpp').read_text()
for key in ('SM_WarmRail','SM_Ornata','SM_RailAnt','M_FieldTimber','M_Ornata'):
    assert key in q,key
for key in ('Breath','Lookout','Cycle','Stride','Strike'):
    assert f'SetScalarParameterValue(TEXT("{key}")' in q and f'GetScalarParameterValue(TEXT("{key}")' in q
assert 'SetBoundsScale' in q and 'DestroyComponent()' in q
assert 'LineTraceTestByChannel(' in q and 'W.View.Vector()' in q and 'W.Eye' in q
assert 'NearRail' in q and 'RailAnimal.Tick(' in q and 'RailWatch.Tick(' in q
assert 'TickRail(' in walk and walk.index('TickRail(')>walk.index('if(Launch) Launch->Pose(Dt)')
assert 'Margin.Note(' in f and 'Story.Reply(Choice,' in f and 'Story.Margin.Restore(' in f
assert 'AddRailSight(' in f and 'SetStringField(TEXT("kind"),TEXT("day_gecko"))' in q
assert 'PreviewRail(' in (s/'StreamWarmup.cpp').read_text()
assert 'PreviewRail(' in (s/'BeachRecorder.cpp').read_text(), 'missing capture prewarm'
assert 'Recorder->Capturing()' in walk.split('Spur->TickRail(')[1].split(';')[0], 'recording warmup gave the animal a head start'
assert 'Remote.Awake' not in q, 'a still observer must not have to wiggle the mouse'
assert 'if(!Available){RailWatch={};return;}' in q and '!W.Field->AtRest()' in q
assert 'SM_Ornata' in (root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
assert 'expedition/warmrail' in (root/'Tools/rebuild.py').read_text()
print('Gate transform, per-tick habitat, visible encounters, memory and native bindings present.')
