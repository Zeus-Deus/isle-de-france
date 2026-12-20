"""The last letter stays on the glass as the reader folds down."""
from pathlib import Path
body=(Path(__file__).resolve().parents[2]/'Source/Morne/Fieldwork.cpp').read_text()
pose=body.split('void FFieldwork::SetPose(float Dt)',1)[1].split('void FFieldwork::Pose(',1)[0]
# Read and Signal(close) both release the channel immediately. While the
# panel is closing, even a completed reply belongs to that old piece of glass.
assert 'Listening=Aside=false' in body.split('void FFieldwork::Read()',1)[1].split('bool FFieldwork::SignalReady',1)[0]
assert 'if(Request==TEXT("close"))Listening=Aside=false;' in body
guard=pose.split('const int32 Card=',1)[0].split('if(')[-1].split(')')[0]
assert {'Listening','Transit<=0','Unfold>0'}<=set(t.strip() for t in guard.split('&&')), 'folding the field set changes its visible letter'
assert pose.count('SetScalarParameterValue(TEXT("Slip"),')==1
assert pose.index('FieldSet->SetHiddenInGame(')<pose.index('const int32 Card=')
print('No channel change while the field set is folding.')
