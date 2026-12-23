"""Exercise the player's space choice. A passing portable walker isn't a dry eye.

Run the ordinary-input return through both crossings and the old room as well.
"""
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[2]
src=root/'Source/Morne'
court=(src/'TideCourt.cpp').read_text()
lens=(src/'Snorkel.cpp').read_text()
press=(src/'Intake.cpp').read_text()
boat=(src/'Skiff.cpp').read_text()


def body(text, name, next_name):
    return text.split('FSkiff::'+name+'(',1)[1].split('FSkiff::'+next_name+'(',1)[0]


def dry():
    for first,last in [('CourtStep','QuayFoot'),('CourtPose','ReadBars'),('CourtSound','DescribeCourt')]:
        part=body(court,first,last)
        assert 'FGlassRow::' in part,first+' still assumes a diver west of the pool'
    assert 'FGlassRow::' in body(lens,'WaterLens','RehearsePass'),'the underwater lens reaches the market'
    assert 'FGlassRow::' in body(boat,'Use','Follow'),'the household tries to use the garden valve'
    assert 'FGlassRow::' in body(court,'DescribeCourt','RecordCourt'),'there is no market for the visitor'
    assert 'FGlassRow::' in body(press,'IntakePose','DescribeIntake'),'the ward is still visible through the stair'
    assert 'FGlassRow::' in press.split('FSkiff::DescribeIntake(',1)[1],'wrong inlet on the stair'
    print('Waterline, foot, sight, approach and room selection are connected; check the travel in Unreal.')


def mount():
    works=(src/'FreightWorks.cpp').read_text()
    assert 'Shelf.Branch.Glass=' in press,'the district is not mounted'
    assert 'SM_WashPass' in works and 'SM_Undercroft' in works,'no closed option under the west wall'
    for part in ('SM_GlassTurn','SM_RowNorth','SM_RowSouth','SM_RowSoffit','SM_RowFlags','SM_GatherLens','SM_GatherLight','SM_BreadOven','SM_OvenStock','SM_MarkedLoaf'):
        assert part in works,part
    assert 'IsRegistered()' in works and 'GetMaterial(0)' in works
    assert 'DestroyComponent()' in works and 'OpenRow()' in court
    assert 'glass_available' in press and 'glass_row' in court
    assert 'WarmIntake(' in boat and 'glass' in body(press,'WarmIntake','DeskReach').lower()
    print('Cold assembly and prewarm paths are wired. Check a missing piece in a new game.')


if __name__=='__main__':
    for test in sys.argv[1:] or ('dry','mount'):{'dry':dry,'mount':mount}[test]()
