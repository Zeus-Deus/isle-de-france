"""Bind the pure walk and hand tests to the live code paths. Play them separately."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]
s=root/'Source/Morne'
q=(s/'TideCourt.cpp').read_text();k=(s/'Skiff.cpp').read_text()
d=(s/'Below.cpp').read_text();w=(s/'Snorkel.cpp').read_text()
for part in ('Body','Tools','Channel','Flow','Salt','Shutter','Lift','Street','Handle'):
    assert 'SM_DryGarden'+part in q,part
for old in ('107.55','115.35','SeatAt(112.','A.X>99.2'):
    assert old not in q+k,('old position',old)
assert 'Shelf.Branch.Available' in q and 'Shelf.Branch.LowWater' in q
assert 'GardenLift->SetWorldTransform(' in q and 'DryGardenLogic.Spindle(' in q
assert 'Court.Guide(Swimmer,Home,Shelf.Branch)' in k
assert 'GardenHandle[' in q and 'GripGap()' in q and 'GardenLogic.Angle(' in q
assert 'DryGardenLogic.Busy()' in w and 'DryGardenLogic.Busy()' in d
assert 'GardenVisibility(' in q.split('void FSkiff::WarmCourt')[1].split('void FSkiff::CourtStep')[0]
assert 'DryGardenLogic.Abort()' in k and 'PersistStory()' in q
assert 'Handle(6+int(DryGardenLogic' not in q,'a boot landing is not the sound of the feed'
for key in ('garden_available','garden_held','garden_gap_mm','garden_angle','garden_state','garden_refusal','garden_crossing','garden_lift','garden_water'):
    assert 'TEXT("'+key+'")' in q,key
print('The garden shares the player, loaded grip, off-clock warm-up and return guide. Verify running contacts, audio and visuals separately.')
