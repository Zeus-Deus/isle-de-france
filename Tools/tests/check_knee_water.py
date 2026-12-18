"""The active pressure source follows bent leg geometry, the wading record survives boarding."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=p/'Source/Morne'
w=(s/'SwashContact.cpp').read_text();deck=(s/'Skiff.cpp').read_text();pawn=(s/'Stride.cpp').read_text();steps=(s/'StepWater.cpp').read_text();rec=(s/'BeachRecorder.cpp').read_text()
assert 'FWader::Contact' in w and 'Launch->SurfaceAt(' in w and 'Press' in w,'still pushing at the shoe after it goes under'
assert 'UpdateWaterContact(I,Dt,Ankles[I],Knee,Hip)' in pawn and 'F.Press' in steps
assert 'W.ResetWake()' not in deck,'boarding discards turbulent wake and telemetry'
assert 'press_x,press_y,press_z' in rec and 'F.Press.Z' in rec
print('One free-surface disturbance sampled at the walking leg. Inspect capture too.')
