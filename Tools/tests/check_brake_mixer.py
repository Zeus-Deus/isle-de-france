"""One moving sound, no prewarm or observation cues. Listen in play too."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(root/'Intake.cpp').read_text();mix=(root/'ShoreSound.cpp').read_text()
assert 'FBrakeAudio' in (root/'ShoreSound.h').read_text(),'silent shaft'
assert 'BrakeSound.Next()' in mix and mix.count('BrakeSound.Next()')==1
assert mix.index('BrakeSound.Next()')<mix.index('L+=C==0?Freight.L:Freight.R;')<mix.index('L+=Wet.Value*')
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'BrakeSound' not in warm
pose=press.split('void FSkiff::IntakePose(',1)[1].split('void FSkiff::DescribeIntake(',1)[0]
assert 'BrakeSound.Leave()' in pose.split('if(!Show)',1)[1].split('return;',1)[0]
assert 'W.Sound->BrakeSound={}' in press.split('void FSkiff::ResetIntake(',1)[1].split('if(!Works)',1)[0]
assert 'BrakeSound.Track(Run.Brake' in pose and 'Hoist.Tray.Z' in pose
assert 'Shelf.Branch.Freight' in pose.split('if(W.Sound)\n    {')[-1]
assert 'BrakeSound' not in press.split('void FSkiff::DescribeIntake(',1)[1]
print('Motion feeds the stereo path before immersion. Reset, departure, warmup and inspection separated.')
