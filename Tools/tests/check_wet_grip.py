"""A closed grip replaces the open hand; neither hidden nor doubled fingers are OK."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
s=p/'Source/Morne';code=(s/'Below.cpp').read_text();b=(s/'BeachRecorder.cpp').read_text()
assert 'left_open,right_open,right_hold' in b,'cannot tell missing mesh from a loaded grip'
record=code.split('void FSkiff::RecordGauge(')[-1]
for name in ['Scull[0]','Scull[1]','TorchHand','DepthNeedle','DepthAir','Beam']:
    assert name+'->bHiddenInGame' in record or name+'->IsVisible()' in record, name
assert 'T.Arms[0].Forearm->SetWorldScale3D(FVector::OneVector)' in code
assert 'T.Arms[0].Forearm->SetWorldScale3D(FVector(1.,-1.,1.))' in code
print('Distinct palm, grip, dial and light visibility recorded. Compare with the actual contacts.')
