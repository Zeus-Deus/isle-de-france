"""Held heading is a user choice, including during assisted movement."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
a=(p/'Source/Morne/Snorkel.cpp').read_text();g=(p/'Source/Morne/Skiff.h').read_text();b=(p/'Source/Morne/Skiff.cpp').read_text()
assert 'SwimLook' in a and 'SwimLook' in g and 'SwimLook' in b,'line overrides manual gaze halfway through a swim'
assert 'TurnRate' in a and 'TrimPitch' in a and 'FindDeltaAngleDegrees' in a
assert a.index('SwimLook',a.index('if(ToRail || ToReef)'))<a.index('const double TargetYaw')
assert 'ToRail' in a and 'Faces(' in a and 'TrimYaw' in a and 'Swimmer.Rest()' in b
print('Head can turn without releasing the swim line. Check gaze, return and controls with the player.')
