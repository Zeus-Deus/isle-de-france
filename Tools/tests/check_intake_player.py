"""A clock and a blueprint are not an occupied room. Check the real consumer.
Run the route in the game as well; this check cannot establish visual quality.
"""
from pathlib import Path
s=Path(__file__).resolve().parents[2]/'Source/Morne'
k=(s/'Skiff.cpp').read_text();q=(s/'TideCourt.cpp').read_text()
b=(s/'Below.cpp').read_text();h=(s/'Skiff.h').read_text()
n=(s/'Snorkel.cpp').read_text();m=(s/'ShoreSound.cpp').read_text()
assert 'PrepareIntake(' in q and 'IntakePose(' in k,'the new district cannot open in a real game'
c=(s/'Intake.cpp').read_text()
for tag in ('MeasureStreet','SideDraw','Headworks','Charge','Clockwork','Reed','Flap','Chute','Runout','Filch','Sump','GaugePond','Carbon','CarbonStand'):
    assert 'SM_'+tag in c,tag
for token in ('Leaf','LastLeaf','Feed','Select','Strike','Sink'):
    assert c.count('TEXT("'+token+'")')>=2,token
for token in ('Knock.h','FKnock','PrepareIntake','IntakePose','UseIntake','WarmIntake','DescribeIntake'):
    assert token in h,token
for token in ('UseIntake(','WarmIntake(','DescribeIntake(Out','Knock.Busy()','Knock.Cancel('):
    assert token in k,token
assert 'Knock.Busy()' in n and 'Knock.Cancel(' in n and 'Knock.Busy()' in b
assert 'Beam->GetForwardVector()' in c and 'Beam->GetComponentLocation()' in c
assert 'W.InFrame(' in c and 'FRunSight::AtWeighing(' in c and 'FRunSight::Read(' in c
assert 'W.Rehearsal' in c and 'W.Recorder->Capturing()' in c
assert 'Shelf.Branch.Street' in q+k+c and 'DestroyComponent()' in c
assert 'PersistStory()' in c and 'StoryState().Shift' in c and 'GetComponentTransform()' in c
assert 'Intake.Next()' in m and 'Intake.Land(' in c and 'Intake.Roll(' in c
for key in ('intake_available','intake','register_ready','register_mm','register_busy','register_face','witness','delivery','recipient','filter_job','filter_load','filter_sent'):
    assert 'TEXT("'+key+'")' in c,key
print('A running shift with one player hand, one lamp and one acoustic path; play both routes separately.')
