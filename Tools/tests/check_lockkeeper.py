"""Read an Oren fitting and independently unpack its WRK1 transfer.

Usage: python -IB Tools/tests/check_lockkeeper.py FITTED EMPTY_TRANSFER_DIR
"""
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / 'expedition'))
sys.path.insert(0, str(TOOLS / 'tests'))
import check_tailor
import workers


def transfer(d, dst):
    dst.mkdir(parents=True, exist_ok=False)
    target = dst / 'SK_Oren.bin'
    workers.encode(target, d)
    with target.open('rb') as f:
        assert struct.unpack('<4sIII', f.read(16)) == (b'WRK1', len(d['p']), len(d['tri']), 61)
        for name, parent, pivot in zip(d['bones'], d['parent'], d['pivot']):
            record = struct.unpack('<32si3f', f.read(48))
            assert record[0].rstrip(b'\0').decode() == name and record[1] == parent
            assert np.array_equal(record[2:], pivot)
        vertices = np.fromfile(f, dtype='(3,)f4,(3,)f4,(2,)f4,(3,)f4,f4,u4,(4,)u1,(4,)u1', count=len(d['p']))
        for i, key in enumerate('p n uv albedo rough surface joint weight'.split()):
            assert np.array_equal(vertices['f'+str(i)], d[key]), key
        assert np.array_equal(np.fromfile(f, '<u4', d['tri'].size), d['tri'].ravel())
        assert not f.read(1)


def inspect(folder, destination):
    packet = folder / 'Oren.npz'
    assert packet.is_file(), 'missing dressed Oren packet at the work rail'
    check_tailor.check(packet)
    with np.load(packet, allow_pickle=False) as data:
        d = {k: data[k] for k in data.files}
    p, t, s, uv, w, j, bones, J = (d[k] for k in 'p tri surface uv weight joint bones pivot'.split())
    rig = (TOOLS.parent / 'Source/Morne/WorkRig.h').read_text()
    assert bones.dtype == '<U11' and bones.tolist() == re.findall(r'"(\w+)"', rig.split('Bone[Count]={')[1].split('};')[0])
    assert d['parent'].tolist() == list(map(int, rig.split('Parent[Count]={')[1].split('};')[0].split(',')))
    assert len(bones) == 61 and set(j[w > 0]) >= set(range(1,61))
    assert 80000 <= len(t) <= 115000 and set(s) == set(range(8))
    assert 1.69 < p[:,2].max() < 1.81 and .052 < J[-2,1]-J[-1,1] < .073
    assert p[(s==0) & (abs(p[:,1])<.08),0].max() > J[-1,0] + .034
    assert (uv.min() >= 12/2048 and uv.max() <= 1-12/2048)
    assert ((s==1) & (p[:,2] > J[-1,2]+.06) & (d['albedo'].mean(1)>.25)).sum() > 900
    assert np.count_nonzero((s==2) & (uv[:,0]<.5) & (uv[:,1]>.5))>3000
    for sign, side in [(1,'r'),(-1,'l')]:
        def joint(k): return J[bones.tolist().index(k+'_'+side)]
        boot = (p[:,1]*sign>0) & (s==3) & (p[:,2]<joint('calf')[2])
        assert p[boot,2].min()==0 and p[boot,2].max()>joint('calf')[2]-.1
        assert np.ptp(p[boot & (p[:,2]==0),0])>.17
        assert np.count_nonzero((p[:,1]*sign>0) & (s==7) & (p[:,2]<.045) & (p[:,0]<0)) > 160
        assert .25 < np.linalg.norm(joint('upperarm')-joint('lowerarm')) < .36
        assert .215 < np.linalg.norm(joint('lowerarm')-joint('hand')) < .31
        assert joint('hand')[0] < joint('index_03')[0] and joint('lowerarm')[2] > joint('hand')[2]
    with Image.open(folder/'T_Oren.png') as im:
        assert im.size==(2048,2048) and im.mode=='RGB' and 'transparency' not in im.info
    transfer(d,destination)
    print('Oren: WorkRig, cast proportions, materials, weighted gear and WRK1 readback PASS')


if __name__ == '__main__':
    inspect(*map(Path,sys.argv[1:]))
