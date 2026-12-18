"""Bind every stair, handle and seal to the existing body. Full dynamic checks need a take."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=root/'Source/Morne';swim=(s/'Snorkel.cpp').read_text();deck=(s/'Skiff.cpp').read_text()
assert (s/'TideCourt.cpp').is_file(), 'no second waterline'
court=(s/'TideCourt.cpp').read_text();pose=swim.split('void FSkiff::SwimPose(')[1].split('void FSkiff::WaterLens(')[0]
assert 'CourtStep(' in swim and 'QuayFoot(' in pose,'gait never reaches the swimmer'
assert 'Court.Support' in pose and 'OnStair' in pose and 'Planted' in pose and 'Foot.Span=' in pose
assert 'GateHand(' in pose and 'GateHand(' in court,'pull not bound to a wrist'
assert 'Sleeve(' in court and 'Mask->SetWorld' in court, 'no articulated mask lift'
assert 'Gate.Handle' in court and 'HandleGap' in court
assert 'Seal(4)' in deck and 'Seal(5)' in swim,'hardware must sound once on the true change, not on every draw'
assert 'CourtSound();' in deck and 'W.Sound->Refuge(' in court
assert deck.index('W.Sound->Ocean(')<deck.index('CourtSound();')
assert 'SurfaceAt(' in (s/'SwashContact.cpp').read_text()
assert 'Support' in (s/'Below.cpp').read_text() or 'MaskLift' in (s/'Below.cpp').read_text()
assert 'OpenLevel' not in court and 'SetViewTarget' not in court
print('Continuous body, gait, lamp, handle, mask and one-shot cue wiring. Check the same take in both directions.')
