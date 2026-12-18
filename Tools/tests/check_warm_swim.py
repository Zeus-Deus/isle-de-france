"""A low reciprocal view triggers work invisible from the deck or grove."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
code=(s/'Skiff.cpp').read_text();p=code.split('if(SeaCheck>0)')[-1].split('if(On())Body')[0]
assert ('WaterLens(true)' in p or 'WaterLens(W.Eye.Z<0.)' in p) and 'WaterLens(false)' in code
assert 'InletReturn' in p and '90.' in p,'return to the beach after resurfacing was not drawn from this height'
assert 'FSkiff::SettleAt' in (s/'StreamWarmup.cpp').read_text() and 'FSkiff::SettleAt' in (s/'BeachRecorder.cpp').read_text()
print('Above and below the same surface in both warm paths. Verify pending throughout a live return.')
