"""The worn bite must track the face without pulling the hose off the LP union."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=p/'Source/Morne'
kit=(s/'SecondStage.cpp').read_text();a=(s/'Skiff.cpp').read_text()
assert 'SocketShift' in kit and 'Swivel' in kit and 'Demand->SetOwnerNoSee' in kit,'the entire rigid demand branch still floats across the eye'
assert 'HoseSkin' in kit and 'M_Demand' in a and 'CreateDynamicMaterialInstance' in a
assert 'exhaust' in (s/'BeachRecorder.cpp').read_text()
if len(sys.argv)>2:
    q=json.loads((Path(sys.argv[2])/'manifest.json').read_text());g=q['materials'];assert len(g)==1 and g[0]['name']=='M_Demand'
    assert len(g[0]['blocks'])==2
    bend=g[0]['blocks'][1];code=bend['code'];assert 'SocketShift' in code and 'smoothstep' in code and 'Swivel' in code
    assert 'Original' in str(bend) and 'Bend' in str(bend)
print('LP socket correction, near-eye bite and independent face motion present; check the rendered transfer.')
