"""Check the clock boundary that portable portage tests cannot reach."""
from pathlib import Path

src = Path(__file__).resolve().parents[2] / 'Source/Morne'
pose = (src / 'Intake.cpp').read_text().split('void FSkiff::IntakePose(', 1)[1]
stroke = pose.split('DrawPortage(Run,Show);', 1)[1].split('Court.Laden=', 1)[0]
before, tick = ''.join(stroke.split()).split('SpareCarry.Tick(', 1)
assert 'if(!Preview&&W.StreamMix&&!W.Remote.Awake)SpareCarry.Cancel();' in before, \
    'an unattended hand must be disarmed before it can take the screen'
assert tick.startswith('Run,Preview?0.:Dt,'), 'only previews freeze hand recovery'
print('Idle stream disarms contact but runs the hand clock. Check cancellation before and after transfer in play.')
