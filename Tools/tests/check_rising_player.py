"""The wearer's shirt must not pass over the eyes on leaving the water."""
from pathlib import Path
import re

src = Path(__file__).resolve().parents[2]/'Source/Morne'
read = lambda n: (src/n).read_text()
skiff, swim, walk, body = map(read, ('Skiff.cpp', 'Snorkel.cpp', 'BeachWalker.cpp', 'Stride.cpp'))
rising = read('Rising.h')
tall, drop = map(float, re.search(r'Tall=([\d.]+),Drop=([\d.]+)', rising).groups())
high, low = map(float, re.search(r'Height=FMath::Lerp\(([\d.]+)f,([\d.]+)f,Crouch\)', walk).groups())
assert (high, high-low) == (tall, drop), 'the walk crouches to another height'
assert 'GetUp(W.Eye);' in swim.split('found the sand', 1)[0], 'stands up in one frame'
assert 'Eye=P+Shift+Facing.RotateVector(' in walk and 'Centre=GetActorLocation()+Shift;' in body, 'eyes and chest are moved apart'
step = skiff.split('bool FSkiff::Step(', 1)[1]
assert step.index('Rise(Dt);') < step.index('SwimStep(Dt'), 'a frame late'
assert 'Rising.Busy())W.Eye.Z=W.GetActorLocation().Z+W.Height-3.*' in skiff, 'the eyes trail the collar'
for text, where in ((skiff, 'Reset'), (skiff, 'Plunge')):
    part = text.split('FSkiff::%s()' % where, 1)[1][:2600]
    assert 'Rising.Stop();W.Shift=FVector::ZeroVector;' in part, where+' leaves the body off its root'
pose = skiff.split('void FSkiff::Pose(', 1)[1]
assert pose.index('Rising.Busy())W.Eye.Z=') < pose.index('RisePose();') < pose.index('OutfitPose();'), 'limbs placed from another eye'
way = skiff.split('void FSkiff::RisePose()', 1)[1].split('void FSkiff::Rise(', 1)[0]
assert 'if(!RiseArms)return;' in way and way.count('Part->SetHiddenInGame(true)') == 2, 'two pairs of arms are left on'
assert 'if(On() || Swimming()){RiseArms=false;return;}' in way, 'the swimming arms blink out'
assert 'LowHip=Keep(W.Body[6])' in skiff.split('void FSkiff::GetUp(', 1)[1], 'nothing to come from'
print('Body and eyes leave the water together.')
