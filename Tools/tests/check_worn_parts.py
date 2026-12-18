"""Check real component selection. Point gaps alone can pass through a closed hand."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
def src(name):return (root/'Source/Morne'/(name+'.cpp')).read_text()
wet,tools,court,deck,rec=[src(k)for k in ('Snorkel','Below','TideCourt','Shipboard','BeachRecorder')]
assert 'SM_CrankHand' in tools and 'CrankGrip' in deck and 'CrankGrip' in wet,'open scull still enters ceramic barrel'
assert '11.7' not in court.split('void FSkiff::GateHand(')[1].split('FTransform FSkiff::RaisedMask')[0]
assert 'CrankGrip' in tools.split('void FSkiff::DiveArm(')[1] and 'GripTime' in tools,'watch controls loaded wrist'
assert 'CrankGrip->GetComponentTransform()' in court+tools and 'GripGap' in court+tools,'need real palm-to-crank witnesses'
assert 'SM_DiverBootLeft' in wet and 'SM_DiverBoot' in wet and 'SM_LooseFinLeft' in wet and 'SM_LooseFin' in wet,'boots and empty pockets should be separate mounts'
assert 'Boot[' in wet and 'Loose[' in wet and 'Boot[' in court and 'Loose[' in court
for col in ('crank','left_sole','right_sole','loose_fins','fingers','stowage'):assert col in rec,col
print('Distinct loaded and open left hand, independent boot and stowed fins. Verify in play.')
