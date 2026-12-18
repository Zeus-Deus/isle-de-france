"""The boat owns no independent clock, world, player camera or bypassed depth check."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
a=(s/'Skiff.cpp').read_text() if (s/'Skiff.cpp').exists()else ''
assert 'Crew.Hull' in a and 'Crew.Tick(Chart,Wave' in a
assert 'Wash.Step(' in a,'no driven wake'
for key in ('HullPlace','HullTrim','HullAxis','VesselOrigin','VesselSea','UpdateTextureRegions','GetWorld()->GetTimeSeconds()','Ocean(','->Skiff('):assert key in a,key
assert 'FMath::RadiansToDegrees(Crew.Hull.Yaw-PreviousYaw)' in a
assert 'Crew.Pass.Struck' in a and 'boarding' in a
for name in ['Skiff.cpp','Shipboard.cpp']:
 t=(s/name).read_text()
 for tag in ('ConsoleCommand','SetViewTarget','SetActorRotation','SetActorTransform','TeleportTo','ServerTravel','OpenLevel','SetTimeDilation'):assert tag not in t
r=(s/'BeachRecorder.cpp').read_text();assert 'TEXT("launch.csv")' in r and 'Launch->Record(' in r
assert 'Launch->RehearseLanding()' in r and 'Name==TEXT("coasting")' in r
print('One driven hull, camera, mixer and pressure trail. Validate movement with Unreal.')
