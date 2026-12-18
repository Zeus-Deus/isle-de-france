"""One portable grip, one cylinder and one face plate. Qualify against applied component data."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'Skiff.cpp').read_text(); body=(p/'Shipboard.cpp').read_text();relay=(p/'SurveyRelay.cpp').read_text()
assert (p/'Outfit.h').is_file() and (p/'SecondStage.cpp').is_file(),'the bottle is permanently bolted to the rack'
s=(p/'SecondStage.cpp').read_text()
for tag in ('SM_LaunchMask','SM_LaunchReg','SM_LaunchBottle'):
    assert (s+a).count('TEXT("'+tag+'")')==1
assert 'SM_LaunchFit' not in s+a and 'SM_LaunchRack' in a
for tag in ('Bottle->SetWorldTransform','Demand->SetWorldTransform','Mask->SetWorldTransform','FrameAtSea','Grip','Settle','360.','SetHiddenInGame','GetComponentTransform()'):assert tag in s,tag
for tag in ('SwimPose','OutfitPose','Crew.Dress()','EStop::Bottle','TEXT("bottle")','SetBoolField(TEXT("equipped")'):assert tag in a,tag
assert 'FittingArm(' in body and 'Kit.Action()' in body and 'Kit.Busy()' in body
assert 'bottle' in relay and 'outfit.csv' in (p/'BeachRecorder.cpp').read_text()
assert 'Launch->Follow(TEXT("bottle"))' in (p/'Fieldwork.cpp').read_text()
for word in ('TeleportTo','DisableAllScreenMessages','SetViewTarget','SetActorTransform','SetTimeDilation','LoadMap','OpenLevel','SetGlobalTimeDilation','SpawnActor<ACamera'):assert word not in s
print('Mask, grip, single vessel rack, held and worn states connected. Inspect the physical transition.')
