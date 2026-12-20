"""Read both ordered skeletons back; make the native office fall back as a unit."""
from pathlib import Path
import sys,struct,re
s=Path(__file__).resolve().parents[2]/'Source/Morne'
a=Path(sys.argv[1])
for who in ('Senn','Neri'):
    buf=(a/('SK_'+who+'.bin')).read_bytes()
    magic,n,t,count=struct.unpack_from('<4sIII',buf)
    assert magic==b'WRK1' and count==61
    names=[]
    for i in range(count):
        start=16+48*i;name=buf[start:start+32].split(b'\0')[0].decode('ascii');names.append(name)
    bound=(s/'WorkRig.h').read_text().split('Bone[Count]={')[1].split('};')[0]
    assert re.findall('"([A-Za-z0-9_]+)"',bound)==names,who
assert (s/'IntakeCrew.cpp').is_file(), 'nobody wears either coat in the street'
owner=(s/'IntakeCrew.cpp').read_text()
room=(s/'Intake.cpp').read_text()
for part in ('SK_Senn','SK_Neri','M_Senn','M_Neri','Rig_Senn','Rig_Neri'):
    assert part in owner,part
for token in ('GetRefSkeleton()','GetBoneIndex(','FWorkerPose::Bone','FWorkerPose::Count','SetSkinnedAssetAndUpdate(','BoneSpaceTransforms','RefreshBoneTransforms(','DestroyComponent()','FSennTask::Sample(','FNeriTask::Sample('):
    assert token in owner,token
assert 'Worker' in room and 'Abandon' in room and 'WarmIntake(' in room
assert 'Remote.Awake' not in owner
print('Both complete workers follow their own jobs; inspect eyes, contacts and poses in gameplay.')
