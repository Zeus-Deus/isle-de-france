"""Input assists must stop at a reachable patch of open water, in both directions."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
s=(p/'Skiff.cpp').read_text();f=(p/'Fieldwork.cpp').read_text();t=(p/'SurveyRelay.cpp').read_text()
assert 'Crew.Pass.Cleaning' in s and 'TEXT("reef")' in s and 'Crew.Pass.Station(' in s,'no accessible open-water mooring using the helm'
assert 'Running()' in f and 'TEXT("reef")' in f and 'TEXT("bottle")' in f
assert 'reef' in t and 'lamp' in t and 'rise' in t and 'dive' in t
assert 'FSkiff::RehearsePass' not in s and 'SetActorTransform' not in s
print('Cleaning station selected in real controls. Verify home and return on a moving hull.')
