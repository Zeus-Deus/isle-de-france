"""Both desks must hold the swimmer whenever their hand pose suspends the gait."""
from pathlib import Path
import re

src = Path(__file__).resolve().parents[2] / 'Source/Morne/Snorkel.cpp'
step = src.read_text().split('bool FSkiff::SwimStep(', 1)[1].split('CourtStep(Dt);', 1)[0]
inputs, motion = step.split('Court.Step(', 1)
for desk in ('Knock', 'WardDesk'):
    assert desk + '.Busy()' in motion, 'the reaching shoulder must stay planted'
    # The movement request must reach Cancel before it is consumed.
    after = inputs.split(desk + '.Cancel(', 1)[1]
    guards = re.findall(r'if\s*\(([^{};]+)\)\s*\{([^{}]*)\}', after)
    assert any(desk + '.Busy()' in test and 'Walk=FVector::ZeroVector;' in body
               and 'Swimmer.Rest();' in body for test, body in guards), \
        f'{desk}: the body can travel while both boots are planted'
print('Both desk withdrawals consume movement and clear drift. Check immediate backing up in play.')
