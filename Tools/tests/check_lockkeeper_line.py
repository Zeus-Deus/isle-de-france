"""Contact of the left hand with the hip-height check line.

Usage: python -IB Tools/tests/check_lockkeeper_line.py Oren.npz keys.json
The line runs along +Y from -0.44 to -0.04. Distances are conservative:
test the entire projection even for a triangle straddling a line end.
"""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).parent.resolve()))
from check_lockkeeper_pose import deform

CENTER = np.array([.227,1.024585618])
RADIUS = .009824861


def clearance(faces):
    p = faces[:,:,[0,2]]-CENTER
    edges = np.roll(p,-1,axis=1)-p
    t = np.clip(-(p*edges).sum(2)/np.maximum((edges*edges).sum(2),1e-20),0,1)
    near = p+edges*t[:,:,None]
    sign = p[:,:,0]*edges[:,:,1]-p[:,:,1]*edges[:,:,0]
    inside = np.all(sign>0,axis=1) | np.all(sign<0,axis=1)
    return np.where(inside,0.,np.linalg.norm(near,axis=2).min(1))-RADIUS


def check(packet,table):
    with np.load(packet,allow_pickle=False) as data:
        d = {k:data[k] for k in data.files}
    seq = json.loads(Path(table).read_text())
    names = d['bones'].tolist()
    turns = [Rotation.from_rotvec([r.get(k,[0]*3) for k in names],degrees=True) for r in seq.values()]
    low = np.array([CENTER[0]-.02,-.44,CENTER[1]-.02])
    high = np.array([CENTER[0]+.02,-.04,CENTER[1]+.02])
    worst = 1.
    checked = 0
    for i,(start,end) in enumerate(zip(turns,turns[1:])):
        for k in range(16):
            rot = start*Rotation.from_rotvec((start.inv()*end).as_rotvec()*(k/16))
            p,_,_ = deform(d,rot.as_matrix())
            q = p[d['tri']]
            mask = (q.max(1)>=low).all(1)&(q.min(1)<=high).all(1)
            gaps = clearance(q[mask])
            checked += 1
            worst = min(worst,gaps.min(initial=1.))
            if list(seq)[i]=='Check' and k==0:
                for finger in ('thumb','index'):
                    j = d['tri'][mask,0]
                    in_band = np.isin(d['bones'][d['joint'][j,0]],[finger+'_0'+u+'_l' for u in '123'])
                    idx = np.argmin(np.where(in_band,gaps,np.inf))
                    assert in_band[idx] and abs(gaps[idx]) < 1.e-5
                    assert (q[mask][idx,:,1]>=low[1]).all() and (q[mask][idx,:,1]<=high[1]).all()
                    print(finger,'triangle',np.flatnonzero(mask)[idx],'gap',gaps[idx])
    print('samples',checked,'worst clearance',worst)
    assert worst >= -1.e-6
    print('hip line touch and release PASS')


if __name__=='__main__':
    check(*sys.argv[1:])
