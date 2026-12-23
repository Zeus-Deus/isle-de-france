"""Engine-side custody. Run the normal-input journey in addition to this wiring check."""
from pathlib import Path
s=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(s/'Intake.cpp').read_text();drive=(s/'Skiff.cpp').read_text();kit=(s/'Below.cpp').read_text()
water=(s/'Snorkel.cpp').read_text();hand=(s/'Shipboard.cpp').read_text();relay=(s/'SurveyRelay.cpp').read_text()
assert 'MountPortage(' in press and 'SpareCarry.Tick(' in press,'the player cannot carry a real spare into the washhouse'
rig=(s/'Portage.cpp').read_text()
for shape in ('SM_FilterCradle','SM_FilterHearth','SM_FilterFan','SM_FilterSling','SM_ClayDisc','SM_BearHand1','SM_BearHand2','SM_BearHand3','SM_BearHand4'):
    assert shape in rig,shape
assert 'DestroyComponent()' in rig and 'IsRegistered()' in rig and 'GetMaterial(0)' in rig
assert 'WarmPortage(' in press and 'ResetPortage(' in press and 'HideBearHands(' in hand
assert 'SpareCarry.Cancel()' in drive and 'SpareCarry.Cancel()' in water
assert 'SpareCarry.Occupied()' in drive and 'SpareCarry.Occupied()' in kit and 'SpareCarry.Occupied()' in water
assert 'SpareCarry.Begin(' in press and 'Court.Laden=SpareCarry.Full()' in press
assert 'ReturnSpare(' not in relay and '.Borrow(' not in relay and '.Fit(' not in relay
assert 'HandsFull()' in relay and 'under_load' in relay
assert 'SeatPointers(' in rig and 'BearArm(' in water and 'Sleeve(' in rig
assert 'CarriedGap(' in rig and 'GetComponentTransform()' in rig and 'TransformPosition(' in rig
assert 'W.InFrame(' in rig and 'LineTraceTestByChannel(' in rig
for item in ['spare_action','spare_available','spare_held','spare_busy','spare_gap','spare_supported','hearth_rate','hearth_turn']:
    assert 'TEXT("'+item+'")' in rig,item
assert 'PersistStory()' in press.split('SpareCarry.Tick(',1)[1] and 'Wash.Wheel()' in rig
print('Hand load, cradle, vent and on-foot controls joined. Verify actual motion and saves with the native player.')
