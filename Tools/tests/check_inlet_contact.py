"""Bind the site insert to actual feet, swimmer and pilot. A sand-only aerial is not a collider."""
from pathlib import Path
import sys
p=(Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2])/'Source/Morne'
a=(p/'Skiff.cpp').read_text();s=(p/'Snorkel.cpp').read_text();m=(p/'Swimmer.h').read_text();q=(p/'PilotChart.h').read_text()
assert 'Rocks.hgt' in a and 'Chart.BindRocks(' in a,'no local rock encounter at runtime'
assert 'Rocks.Depth(X,Y,false)' in q and 'Depth(' in (p/'Passage.h').read_text()
wide=q.split('double SwimDepth(')[1].split('\n    }')[0]
assert 'if(!Under)return Depth(X,Y);' in wide and wide.count('RadiusDepth(')==2,'a diver loses the fin envelope, or a floating swimmer is held to it'
assert 'Chart.SwimDepth(' in s and 'Chart.Sand(' in s and 'ShoreFooting' in m,'no fin envelope on basin edges'
assert 'Chart.SwimDepth(' in m and 'ShoreFooting' in s,'no distinction between an offshore crown and standing room on the beach'
print('Rocks, sand and standing room are separate in the runtime path.')
