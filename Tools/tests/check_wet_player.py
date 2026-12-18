"""Swimming must start by losing the ground, not by opening a separate scene."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
a=(s/'Skiff.cpp').read_text();deck=(s/'Skiff.h').read_text();w=(s/'BeachWalker.cpp').read_text()
assert 'Swimmer' in deck and 'Swimming()' in deck,'deep water has only the walkable-shore limit'
assert 'Launch->Swimming()' in w and 'Launch->CanWade('in w and 'Launch->On()' in w,'no leg to swim transition'
assert 'SwimStep(' in a and 'SwimPose(' in a and 'On()' in a
text=(s/'Snorkel.cpp').read_text()
for tag in ('M_WetPlate','SetVectorParameterValue','AddOrUpdateBlendable','Swimmer','LensPosition','WetPlate','WakeLevel','SetWorldLocationAndRotation','Chart.Depth','Wave(','HideGrips','Sleeve('):assert tag in text,tag
for word in ('TeleportTo','DisableAllScreenMessages','SetViewTarget','SetActorTransform','SetTimeDilation','LoadMap','OpenLevel','SetGlobalTimeDilation','SpawnActor<ACamera'):assert word not in text
print('Shore, kit, eyes and swimmer bound to one pawn; test the transition in the water.')
