"""Light control must reach both the renderer and the strip of lit silt in the port."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'Skiff.cpp').read_text();g=(p/'Skiff.h').read_text();s=(p/'Snorkel.cpp').read_text();c=(p/'Fieldwork.cpp').read_text()
assert (p/'Below.cpp').is_file() and 'ToggleTorch' in g,'no live diving tools'
b=(p/'Below.cpp').read_text()
for tag in ('SM_DepthBody','SM_DepthNeedle','SM_DepthAir','SM_DiverTorch','SM_TorchHand','USpotLightComponent','SetIntensity','SetOuterConeAngle','SetCastShadows','GetComponentTransform()','S.Reserve','S.Surface-S.Z','Crew.Kit.Worn()','Sleeve(','SetWorldTransform('):assert tag in b,tag
for tag in ('LampRay','LampStart','Optical','DiveArm('):assert tag in s,tag
for tag in ('ToggleTorch','DivePose(','SetBoolField(TEXT("lamp")','SetNumberField(TEXT("dial_m")'):assert tag in a+b,tag
assert 'W.Launch->ToggleTorch(' in c and 'Lens->SetFieldOfView' in c
assert 'gauge.csv' in (p/'BeachRecorder.cpp').read_text()
assert all(tag not in b for tag in ('SetViewTarget','SetActorTransform','TeleportTo','SpawnActor<ACamera','AddToViewport','SetTimeDilation'))
print('Live dual pointers, articulated torch, light field and manual read use the original camera.')
