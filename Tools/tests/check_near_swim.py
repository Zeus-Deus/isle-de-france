"""The knees and wrists must yield at swimmer standing height, not drive into the bed."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=(root/'Source/Morne/Snorkel.cpp').read_text()
p=s.split('void FSkiff::SwimPose')[1].split('void FSkiff::WaterLens')[0]
assert 'ForearmAxis' in p and 'Wrist.Z' in p,'forearm, palm and finger clearance must use actual bent elbow and bed'
assert 'KneeRoom' in p and 'Bed+'in p and 'S.Clear'in p,'no room to tuck a shallow knee'
assert 'FrameAtSea()' not in p,'the hull cannot define the swimmer’s limb directions'
assert '27.5,32.4' in p and '39.*39.' in p,'use the same arm and leg lengths as the deck'
print('Shallow scull constraints present; verify the signed transforms from a native take.')
