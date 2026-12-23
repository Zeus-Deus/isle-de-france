"""One independent street display. Do not lose the market at the west end
of the garden or leak its shadows into a missing stair. Also play the route.
"""
from pathlib import Path

src=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(src/'Intake.cpp').read_text()
freight=(src/'FreightWorks.cpp').read_text()
prep=press.split('bool FSkiff::PrepareIntake(',1)[1].split('void FSkiff::ResetIntake(',1)[0]
pose=press.split('void FSkiff::IntakePose(',1)[1].split('void FSkiff::DescribeIntake(',1)[0]
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'DisplayRow(' in pose.split('if(!Show)',1)[0], 'the street disappears when the garden goes dark'
assert 'Row ||' in pose and 'Shelf.Branch.OpenRow()' in pose
assert 'DisplayRow(false)' in press.split('void FSkiff::ResetIntake(',1)[1].split('void FSkiff::WarmIntake(',1)[0]
assert 'DisplayRow(' in warm and 'Glass' in warm
assert 'OpenRow(' in prep and prep.index('OpenRow(')>prep.index('ReleaseKeeper(')
assert 'SM_Undercroft' in freight and 'SM_WashPass' in freight
assert 'FRowLight::Seats' in freight and 'FRowLight::Bays' in freight
assert 'SetCastShadows(true)' in freight and 'SetUseInverseSquaredFalloff(true)' in freight
assert 'SetVisibility(' in freight and 'SetHiddenInGame(' in freight
assert 'Daylight' in freight and 'GetScalarParameterValue' in freight
assert 'GetComponentTransform()' in freight and 'IsRegistered()' in freight
assert 'glass_floor' in press and 'glass_light' in press
print('The lit branch has a separate presentation lifetime. Exercise a missing lens as well as a missing wall.')
