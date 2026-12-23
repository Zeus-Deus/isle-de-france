"""A mesh can have every expected name but the wrong parent at a wrist."""
from pathlib import Path
import sys,struct,re
s=Path(__file__).resolve().parents[2]/'Source/Morne'
rig=(s/'WorkRig.h').read_text()
assert 'Parent[Count]={' in rig,'bone names do not verify a loaded parent chain'
parents=list(map(int,re.findall('-?\\d+',rig.split('Parent[Count]={')[1].split('};')[0])))
for who in ('Senn','Neri','Oren','Iri'):
    buf=(Path(sys.argv[1])/('SK_'+who+'.bin')).read_bytes()
    m,n,t,count=struct.unpack_from('<4sIII',buf)
    assert m==b'WRK1' and count==len(parents)==61
    for i,expected in enumerate(parents):
        parent,=struct.unpack_from('<i',buf,16+48*i+32)
        assert parent==expected and -1<=parent<i and bool(i)==(parent>=0),(who,i,parent,expected)
owner=(s/'IntakeCrew.cpp').read_text()
assert 'GetParentIndex(' in owner and 'FWorkerPose::Parent[' in owner
assert 'MakeFromRotationVector(' in owner and 'Run.Clock()' in owner
print('All four worker hierarchies match, including fingers, toes and face pivots.')
