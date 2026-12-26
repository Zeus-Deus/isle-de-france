"""Source wiring check only; verify sight and motion again in a real player."""
from pathlib import Path

src = Path(__file__).resolve().parents[2]/'Source/Morne'
reef = (src/'Reef.cpp').read_text()
skiff = (src/'Skiff.h').read_text()
pose = reef.split('void FSkiff::ReefPose')[1].split('\n}')[0]
assert 'PrepareLagoon();' in reef and 'FLagoonLife Lagoon;' in skiff
assert pose.count('LagoonPose(')==1
assert pose.index('LagoonPose(')<pose.index('if(!Close && !AtReef)')
assert 'LagoonPose(Preview || InPreview ? 0. : Dt);' in pose
assert 'DescribeLagoon(Out);' in reef.split('void FSkiff::DescribeReef')[1].split('if(!Swimming()')[0]
source = (src/'Lagoon.cpp').read_text()
prepare,rest = source.split('void FSkiff::LagoonPose')
pose,watch = rest.split('void FSkiff::DescribeLagoon')
for bit in ('SM_Hardyhead','SM_Bluefin','M_LagoonFish','CreateDynamicMaterialInstance',
            'DestroyComponent','GetScalarParameterValue','SetBoundsScale'):
    assert bit in prepare,bit
for param in ('Stroke','Effort'):
    assert f'TEXT("{param}")' in prepare and f'TEXT("{param}")' in pose
assert pose.count('Lagoon.Tick(')==1 and pose.index('Lagoon.Tick(')<pose.index('W.Eye')
for bit in ('W.FlatVelocity','W.GetActorLocation','Swimmer.U','Swimmer.V','Crew.Hull','Chart,Wave',
            'GetTimeSeconds','Lagoon.Pose','SetWorldTransform','SetHiddenInGame'):
    assert bit in pose,bit
for bit in ('!Swimming()','!Swimmer.Wet','InPreview','W.Rehearsal','bHiddenInGame',
            'W.View','W.InFrame(Point)','W.Eye','Chart.Depth','Wave(','LineTraceTestByChannel',
            'hardyhead_silverside','bluefin_trevally'):
    assert bit in watch,bit
for bit in ('Remote.Awake','W.Aim','TimeTo','B.Target','B.Rest','B.Hunt','B.Shelf'):
    assert bit not in source,bit
rebuild=(src.parents[1]/'Tools/rebuild.py').read_text()
for tag in ('expedition/lagoon_life','tests/check_lagoon_assets','tests/check_lagoon_player'):
    assert tag in rebuild,tag
print('Lagoon: optional pair, pre-cull tick, off-clock gate, live pose and close sight checks wired.')
