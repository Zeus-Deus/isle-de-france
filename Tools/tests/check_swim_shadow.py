"""A prone head cannot keep facing into the sea floor or project in front of the pupil."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
s=(p/'Snorkel.cpp').read_text();d=(p/'Skiff.cpp').read_text();h=(p/'Skiff.h').read_text()
assert 'SwimCrown' in s and 'FaceShadow' in h,'swimmer neck has no independent head direction'
assert 'SetCastHiddenShadow(' in s and 'SetCastShadow(' in s
assert 'SetHiddenInGame(true)' in s and 'W.Body[7]' in s and 'StandShadow' in d
print('Shadow cranium uncoupled from trunk in swim only; verify pixels, including standing again.')
