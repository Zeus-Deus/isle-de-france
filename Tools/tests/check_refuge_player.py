"""The portable controller and the actual player must see the same withdrawal."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';swim=(s/'Snorkel.cpp').read_text();skiff=(s/'Skiff.cpp').read_text()
assert 'PrepareCourt('in skiff,'no mounted return in the game'
q=(s/'TideCourt.cpp').read_text();assert 'Tongue.cave'in q and 'Shelf.Bind('in q
for name in 'Invert Threshold Sluice Toggle Flume Runs Outfalls SleeveRock LightTrap Cistern Quays Returns Dresser Overburden Scarp Tongue AshRamp CourtPool'.split():assert 'SM_'+name in q,name
assert 'FWeir::Heading' in q and 'FWeir::World' in q and 'FSluice::Lift' in q and 'Gate.Handle' in q
assert 'Court.Step(' in swim and 'CourtPose(' in skiff and 'Court.Use(' in skiff and 'Court.Guide(' in skiff
assert 'Court.Cancel()'in skiff and 'Court.Following()'in skiff and 'Court.Home'in swim
assert 'Enclosure' in swim and 'Surface('in swim and 'W.WetPlate'in swim
assert 'WarmCourt('in skiff and 'Tide' in (s/'BeachRecorder.cpp').read_text() and 'gate.csv' in (s/'BeachRecorder.cpp').read_text()
for k in ('SM_Flume','Air','FWeir::Level','SetIntensityUnits','SetCastShadows','Mask->SetWorld','Sleeve(','QuayFoot('):assert k in q,k
assert 'CourtSound();'in skiff and 'W.Sound->Refuge('in q and 'Seal('in q and 'Guard'not in q.split('CourtPose(')[-1].split('}')[0]
assert 'GateHand(' in swim and 'QuayFoot(' in swim and 'CourtStep(' in swim
print('Mounted passage, input, release, warmup, independently sealed light and sound. Verify in actual gameplay.')
