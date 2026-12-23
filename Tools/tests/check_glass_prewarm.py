"""Exercise the whole open room off-clock, without changing either inventory."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[2]/'Source/Morne'
press=(root/'Intake.cpp').read_text();rig=(root/'Portage.cpp').read_text()
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'ResetPortage(' not in warm and 'StoryState(' not in warm, 'prewarm can put an earned load back'
assert 'Freight.DisplayRow(Glass)' in warm, 'no open undercroft during the freight draw'
assert 'At>=24' in rig.split('void FSkiff::WarmPortage(',1)[1].split('FTransform FSkiff::SlingFrame(',1)[0]
views=warm.split('Views[]={',1)[1].split('};',1)[0]
count=views.count('{')
limit=int(re.search(r'SettleAt=(\d+);',(root/'Skiff.h').read_text()).group(1))
assert count>=29 and limit-3-121-162>=4*count-1
assert 'W.Eye=Location(' in warm and 'FWeir::Heading+View.Yaw' in warm and 'WaterLens(true)' in warm
print('All',count,'intake views are covered by the original player warmup without a stock reset.')
