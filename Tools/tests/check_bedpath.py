"""The underwater receiver and water column must see the same angle in radians."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={d['name']:d['blocks'][0] for d in m['materials']}
for tag in ('M_IndianOcean','M_Calcite'):
 b=q[tag];assert b['inputs'].get('Incidence')=='S:0.19896753' and 'cos(Incidence)/1.333' in b['code'],tag+' has no incident solar ray'
root=Path(__file__).resolve().parents[2];s=(root/'Source/Morne/BeachWalker.cpp').read_text()
for obj in ('Water','Beach'):
 assert obj+'->SetScalarParameterValue(TEXT("Incidence"),FMath::DegreesToRadians(DayAngle));' in s, 'solar elevation not supplied to '+obj
print('Solar angle sent to surface layer and calcite at runtime')
