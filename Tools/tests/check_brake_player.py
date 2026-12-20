"""An open stair must be backed by its actual room and mounted machinery.
Check the consumer here. Exercise the gallery, omission and return in game.
"""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(root/'Intake.cpp').read_text();crew=(root/'IntakeCrew.cpp').read_text()
stair=(root/'TideCourt.cpp').read_text();travel=(root/'Skiff.cpp').read_text()
assert 'Shelf.Branch.Freight=' in press,'the real player can never take the stair'
assert 'Freight.Mount(' in press and 'Freight.Seal(' in press
assert 'if(!Show)' in press and 'Freight.Hide()' in press
assert 'Freight.Draw(' in press and 'Freight.Describe(' in press
assert 'if(Shelf.Branch.Freight)' in stair and 'Bounce(' in stair.split('if(Shelf.Branch.Freight)',1)[1]
assert 'WarmIntake(' in travel and 'SettleAt' in travel
assert 'FBrakeRig::Pose(' in press and 'Brake->Take(P)' in crew
body=crew.split('void FIntakeCrew::Draw(',1)[1].split('void FIntakeCrew::RecordFit',1)[0]
assert body.index('FNeriTask::Sample(')<body.index('Brake->Take(P)')<body.index('Tool->SetWorldTransform(')
components=(root/'FreightWorks.cpp').read_text()
for tag in ('Undercroft','FreightStair','FreightFrame','FreightTray','FreightRings',
            'FreightWheel','FreightShoe','FreightFork','FreightHatch','FreightLine'):
    assert 'TEXT("SM_'+tag+'")' in components,tag
for name in ('SM_FilterSling','SM_ClayDisc'):
    assert name not in components,'do not spawn another load'
for key in ('DestroyComponent()','SetWorldTransform(','GetMaterial(0)','GetComponentLocation()',
            'SetHiddenInGame(true)','SM_Sluice','freight_z','freight_load','hatch_lift'):
    assert key in components,key
assert 'Remote.Awake' not in components and '.Tick(' not in components
assert 'GetWorld()->GetTimeSeconds' not in components
assert 'freight_available' in press and 'freight_level' in press
assert 'W.InFrame(' in press.split('void FSkiff::DescribeIntake(',1)[1].split('if(!Works || !Works->Visited)',1)[0]
print('The one hoist shares the worker clock, real pieces, fallback and camera; require native travel separately.')
