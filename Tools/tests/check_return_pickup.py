"""Prove reproducibility and linkage before measuring the played sequence."""
from pathlib import Path
import sys,hashlib,tempfile,numpy as np
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
a=p/'Tools/expedition';s=p/'Source/Morne';court=(s/'TideCourt.cpp').read_text();mix=(s/'ShoreSound.cpp').read_text()
assert 'SM_ReturnPickup' in court and 'SM_ReturnVane' in court,'no sensor mounted on the existing bars'
assert 'ContactDial' in court and 'BeginResponse' in court and 'GetComponentTransform()' in court
assert 'Reply.pcm' in mix and 'FContactDial::Frame(' in mix and '.215f' in mix
assert 'sample_at' in (s/'BeachRecorder.cpp').read_text() and 'vane_deg' in (s/'BeachRecorder.cpp').read_text()
sys.path.insert(0,str(a));import assets,reply,tracepickup
assert Path(tracepickup.__file__).parent==a==Path(reply.__file__).parent
assert np.linalg.norm(tracepickup.NORMAL-[-.908890790,-.312956196,.275637356])<1e-8
assert np.linalg.norm(tracepickup.PIVOT-[101.230111269,6.276306900,1.581660275])<1e-8
with tempfile.TemporaryDirectory() as t:
    lab=assets.Assets(t);tracepickup.build(lab);lab.commit()
    assert set(lab.meshes)=={'SM_ReturnPickup','SM_ReturnVane'}
    for name in lab.meshes:
        v,tri=assets.load(Path(t)/(name+'.bin'));assert np.isfinite(v).all() and tri.max()<len(v)
        assert lab.meshes[name]['mat']=='M_SurveyMetal'
        if name.endswith('Pickup'):assert np.min(v[:,0])>100.89 and np.max(v[:,0])<101.51
        else:
            # The journal is eccentric. Measure the swept hand relative
            # to the centre of the bezel, not the shaft at its lower edge.
            from scipy.spatial.transform import Rotation
            assert .067<np.max(np.linalg.norm(v[:,:3],axis=1))<.070
            for angle in range(-48,49):
                arm=Rotation.from_rotvec(np.deg2rad(angle)*tracepickup.NORMAL).apply(v[:,:3])
                assert np.max(np.linalg.norm(arm+tracepickup.PIVOT-tracepickup.READ,axis=1))<.060
bank=(p/'Content/Field/Reply.pcm').read_bytes();assert len(bank)==2304000
assert hashlib.sha256(bank).hexdigest()=='ab27aab825a4740005aa8481192da1c2ea09831f47ba3b5493735577aafbeac4'
source=reply.pcm();assert source==bank
parts=np.frombuffer(bank,dtype='<i2').reshape(3,192000,2)
assert not parts[:,:160].any() and not parts[:,-160:].any()
for part in parts:assert np.all(np.std(part,axis=0)>200) and np.abs(part.astype(float)).max()<24000
print('Mounted fieldwork pickup, pivot and exact stereo source; check the pointer and played audio in the take.')
