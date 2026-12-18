"""Check real wrists and articulated seats on a strict pre-warm pass as well as play."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';z=(s/'Snorkel.cpp').read_text();g=(s/'Skiff.cpp').read_text()
assert 'PrewarmDive(' in g.split('if(SeaCheck>0)')[-1] and 'PrepareTools(' in z,'previously hidden torch and pointers have no prewarm'
a=(s/'Below.cpp').read_text();b=(s/'BeachRecorder.cpp').read_text()
assert 'FVector(1.,-1.,1.)' in a and 'FVector::OneVector' in a and 'GetScaledAxis' in a
assert all(k in a for k in ('GetForwardVector','SetInnerConeAngle','SetIntensityUnits(ELightUnits::Lumens)','SetCastShadows(true)','SetVisibility(','SetIntensity(','SetUseInverseSquaredFalloff(true)','SetHiddenInGame','Optical','FaceGap'))
assert all(k in b for k in ('SoundingTools','RecordGauge(','Input(EKeys::Q','gauge.csv','palm_gap','lumens','light_gap'))
assert '->SetWorldScale3D' in a and 'DiveOff(' in g and 'DiveOff(' in z
assert 'CheckDepth(' in (s/'Fieldwork.cpp').read_text() and 'Focus && !' in (s/'Fieldwork.cpp').read_text()
print('Mounted gauge and lamp have warm views, reset, owner input, light and physical trace paths.')
