"""Require a real visit in addition to this wiring check. No debug path or second observer."""
from pathlib import Path
import sys
s=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(s/'Intake.cpp').read_text();crew=(s/'IntakeCrew.cpp').read_text();skiff=(s/'Skiff.cpp').read_text()
stream=(s/'Snorkel.cpp').read_text();gear=(s/'Below.cpp').read_text()
assert 'SK_Oren' in crew and 'FOrenTask::Sample(' in crew, 'the receiving floor is unstaffed'
for part in ('M_Oren','Rig_Oren','SM_FreightPost'):
    assert part in crew
for part in ('SM_FreightDryer','SM_FreightHorse','SM_FreightLinen','M_WardLinen','SM_NightDesk'):
    assert part in press,part
for key in ('WardPaper','Wash.Slide()', 'WardDesk.Tick(', 'WardDesk.Begin(', 'DeskGap()', 'FOrenTask::Occupied(', 'ward_ready', 'ward_words', 'ward_hits', 'linen_travel', 'ward_answer', 'GetComponentTransform()', 'W.InFrame(', 'LineTraceTestByChannel('):
    assert key in press,key
for path in (gear,skiff,stream):assert 'WardDesk.Busy()' in path
for path in (skiff,stream):assert 'WardDesk.Cancel(' in path
assert 'WardDesk.Busy()' in stream.split('DeskArm(',1)[0].splitlines()[-1]
assert 'PersistStory()' in press.split('WardDesk.Tick(',1)[1]
assert 'Ward' not in (s/'SurveyRelay.cpp').read_text(), 'the input itself must not write a meeting'
entry=(s/'WardDesk.h').read_text().split('bool Begin(',1)[1].split('FEvent Tick(',1)[0]
assert '.Ask(' not in entry and '.Mend(' not in entry,'caller must wait for actual hand contact'
print('Night shift reaches the same live hands, desk, player eye and save path. Verify the readback in play.')
