"""Check the route from library to the player's eye and both ears. Also play it."""
from pathlib import Path
import sys,json,re
root=Path(__file__).resolve().parents[2]
src=root/'Source/Morne'
plan=(root/'Tools/expedition/courtware.py').read_text()
assert 'wind_line.build(lib)' in plan, 'loose drawer assets absent from the coast recipe'
room=(src/'WindWorks.cpp').read_text();press=(src/'Intake.cpp').read_text()
head=(src/'ShoreSound.h').read_text();paint=(src/'ShoreSound.cpp').read_text()
parts={'SM_'+i for i in ('PeelTray','PeelFork','WindBed','WindRack','WindRail','DrawHead','ClutchWheel',
                         'ReedTube','WindSail','Rind','EastGate','EastThroat','EastTell')}
assert set(re.findall(r'"(SM_\w+)"',room))==parts
assert all(w in room for w in ('IsRegistered()','GetMaterial(0)','M_SurveyMetal','M_Spillway','DestroyComponent()',
                               'SetHiddenInGame','SetWorldTransform','GetComponentTransform()', 'FWindStand'))
prep=press.split('bool FSkiff::PrepareIntake(',1)[1].split('void FSkiff::ResetIntake(',1)[0]
assert 'Drying.Mount(' in prep.split('OpenRow(Piece,Placed())',1)[1]
reset=press.split('void FSkiff::ResetIntake(',1)[1].split('void FSkiff::WarmIntake(',1)[0]
assert 'Drying.Hide()' in reset and 'WindSound={}' in reset
warm=press.split('void FSkiff::WarmIntake(',1)[1].split('bool FSkiff::DeskReach(',1)[0]
assert 'Drying.Draw(' in warm and 'WindSound' not in warm and 'StoryState(' not in warm
assert '75.87' in warm and '82.23' in warm
pose=press.split('void FSkiff::IntakePose(',1)[1].split('void FSkiff::DescribeIntake(',1)[0]
visible=pose.split('Knock.Tick(',1)[1].split('if(!Show)',1)[0]
assert 'Drying.Draw(' in visible and 'Drying.Hide()' in visible and 'FWindRig::Pose(Run.Rind)' in visible
assert 'WindSound.Track(Run.Rind' in visible and 'WindSound.Leave()' in visible and 'SoundPath(' in visible
assert 'FWindAudio WindSound' in head and paint.count('WindSound.Next()')==1
assert paint.index('WindSound.Next()')<paint.index('for (int32 C=0;C<2;++C)',paint.index('WindSound.Next()'))<paint.index('L+=C==0?Line.L:Line.R;')<paint.index('L+=Wet.Value*')
describe=press.split('void FSkiff::DescribeIntake(',1)[1]
assert 'WindSound' not in describe and 'Drying.Describe(' in describe and 'W.InFrame(' in describe
for key in ('wind_drawer_x','wind_drawer_z','wind_intake','wind_cuff','wind_sail','wind_supported'):
    assert key in room,key
if len(sys.argv)>1:
    a=Path(sys.argv[1]);book=json.loads((a/'manifest.json').read_bytes())
    entries=[i for i in book['meshes'] if i['name'] in parts]
    assert len(entries)==len(parts) and {i['name'] for i in entries}==parts
    for e in entries:
        name=e['name'];mat='M_Spillway' if name=='SM_WindBed' else 'M_SurveyMetal'
        assert e==dict(name=name,mat=mat,nanite=False,collision=False,file=name+'.bin') and (a/e['file']).is_file()
    assert (a/'placement.json').exists() and len(book['figures'])>=3
print('Heat, poses, warmup, camera and the stereo path share the installed court. Check its motion and the missing kit in play.')
