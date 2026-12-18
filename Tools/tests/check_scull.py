"""Use actual open swimming hands, not the climbing holds or an overlay."""
from pathlib import Path
import sys
p=(Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2])/'Source/Morne'
a=(p/'Skiff.cpp').read_text();s=(p/'Snorkel.cpp').read_text();h=(p/'Shipboard.cpp').read_text()
assert 'SM_ScullHand' in s and 'Scull[2]' in (p/'Skiff.h').read_text(),'no paired open palms'
assert 'Sleeve(I,Scull[I]' in s and 'FVector(1.,Side,1.)' in s
assert 'Scull[0]' in h.split('void FSkiff::HideGrips()')[1].split('void FSkiff::Sleeve(')[0] and 'Scull[1]' in h,'swimming hands showing on deck'
assert 'Scull[I]' in s.split('void FSkiff::Sounding')[1] and 'lflex,rflex,scull' in (p/'BeachRecorder.cpp').read_text(),'not recording the actual open palm'
assert 'Scull[' in a[a.index('if(SeaCheck>0)'):],'no warm draw of a wet hand'
print('Separate swim hands registered, hidden, prewarmed and recorded; inspect a take.')
