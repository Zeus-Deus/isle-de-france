"""Guard the physical contact and render paths. Run the ordinary walk for actual seating."""
from pathlib import Path
import re
src=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(src/'Intake.cpp').read_text();skiff=(src/'Skiff.cpp').read_text();swim=(src/'Snorkel.cpp').read_text()
gauge=(src/'Below.cpp').read_text();head=(src/'Skiff.h').read_text()
assert 'ProofWindow.h' in head and 'FProofBench' in head,'no hinge at the market'
works=(src/'ProofWorks.cpp').read_text()
for part in ('SM_ProofBed','SM_ProofRub','SM_ProofLeaf','SM_ProofGlass','SM_ProofLatch','SM_Carbon','SM_OvenRail',
             'M_ProofGlass','M_ProofRub','M_SurveyMetal','M_WatchRoll','GetMaterial(0)','IsRegistered()',
             'CreateDynamicMaterialInstance','GetScalarParameterValue','DestroyComponent','SetHiddenInGame',
             'GetComponentTransform()','Equals(','GetStaticMesh()', 'FVector::ZAxisVector'):
    assert part in works,part
for file in (swim,gauge,skiff):assert 'Copying()' in file
assert 'CancelCopy()' in swim and 'CancelCopy()' in skiff
assert 'Copying()' in swim.split('DeskArm(',1)[0].splitlines()[-1]
prep=press.split('bool FSkiff::PrepareIntake(',1)[1].split('void FSkiff::ResetIntake(',1)[0]
assert prep.index('MountBaker(')<prep.index('Copies.Mount(')
pose=press.split('void FSkiff::IntakePose(',1)[1].split('void FSkiff::DescribeIntake(',1)[0]
assert pose.index('OvenPose(')<pose.index('CopyPose(')<pose.index('PersistStory(')<pose.index('if(!Show)')
assert 'Copies.Hide()' in press.split('void FSkiff::ResetIntake(',1)[1].split('void FSkiff::WarmIntake(',1)[0]
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'Copies.Draw(' in warm and '48.57' in warm and '14.92' in warm and 'StoryState(' not in warm
for key in ('CopyBench.Begin(', 'CopyBench.Tick(', 'CopyWindow.Begin(', 'CopyWindow.Tick(', 'CopyWindow.Ask(',
            'DeskGap()', 'CopyBench.Reach()', 'CopyWindow.Reach()', 'CopyBench.Angle()',
            'copy_angle', 'copy_mm','copy_ready','watch_words','watch_mark','watch_mm','watch_ready',
            'GetComponentTransform()', 'W.InFrame(', 'LineTraceTestByChannel(', 'Works->Workers.Listening()',
            'Shift.Ledger.Here()', 'OvenWindow(Face,Mark)', 'Gap', 'Attended'):
    assert key in press,key
for path in ('SurveyRelay.cpp','Fieldwork.cpp'):
    assert not re.search(r'Proof\.(Loaf|Glass|Send|Ask)\(', (src/path).read_text()),'input cannot award an observation'
print('Two real worktops, one wrist and one log. Confirm actual marks, photos, option and reload in play.')
