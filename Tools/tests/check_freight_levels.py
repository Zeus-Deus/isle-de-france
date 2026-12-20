"""Below the intake, one dry camera, not two overlapping jobs."""
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'Source/Morne'
q=(root/'TideCourt.cpp').read_text();i=(root/'Intake.cpp').read_text()
s=(root/'Snorkel.cpp').read_text();k=(root/'Skiff.cpp').read_text()
assert 'P.Z>FWeir::Level+.072' not in q and 'P.Z>Swimmer.Surface+.072' in q, 'the mask drops on a dry walk below the pool'
contact=q.split('void FSkiff::CourtStep(',1)[1].split('bool FSkiff::CanWind(',1)[0]
assert 'QuayGait.Tick(' in contact and 'S.Z-FWeir::Level' in contact and 'QuayGait.Ground(' in contact
assert 'FRefuge::Surface(' in s and 'SurfaceAt(' in (root/'Skiff.h').read_text()
visit=i.split('const bool Visit=',1)[1].split(';',1)[0]
assert 'InStreet(' in visit and 'Swimmer.Z' in visit, 'cannot see the gauge through the floor'
assert 'Works->Workers.Draw(' in i and 'Knock.Tick(' in i
assert 'Intake.Aim(' in i and 'Swimmer.Z' in i.split('const float Path=',1)[1].split(';',1)[0]
print('The foot, air, lens, register and sound respect the separating floor.')
