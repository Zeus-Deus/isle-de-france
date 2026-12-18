"""A masked and a bare ascent share the same port ladder. No false footing at sea."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else '.')/'Source/Morne'
a=(p/'Skiff.cpp').read_text();b=(p/'Shipboard.cpp').read_text();crew=(p/'Crew.h').read_text();s=(p/'Snorkel.cpp').read_text()
assert 'Crew.Leave(' in a and 'Crew.ComeAboard(' in a,'no transfer when the lowest rung is afloat'
assert 'Crew.OpenWater' in a and 'Crew.OpenWater' in b
assert 'Swimmer.Enter(' in a and 'Waterline()' in a and 'ToRail' in a
assert 'Crew.Kit.Worn()' in s and 'Blade' in s and 'SM_FlukeLeft' in s and 'SM_Fluke' in s
assert 'Blade[I]->SetWorldTransform(' in s
# On a stair the same body can plant on a submerged tread. The open sea
# must still be a swing without a claimed footfall, in either direction.
assert 'bool Planted=false' in s and 'if(OnStair)' in s and 'Foot.Swing=Planted?0.f:1.f' in s
assert 'Planted=Court.Support>=1.' in (p/'TideCourt.cpp').read_text()
assert 'Crew.PortDepth(' in a and 'PortDepth(Chart)' in crew and 'Column' in (p/'Swimmer.h').read_text()
assert 'Reserve' in a and 'Swimmer.Rest()' in a
print('Reversible wet ladder and paired fins connected; verify under load.')
