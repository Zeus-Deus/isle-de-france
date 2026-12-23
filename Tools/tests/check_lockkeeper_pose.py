"""Read a fitted Oren and the local rotation-vector reference table.

Usage: python -IB Tools/tests/check_lockkeeper_pose.py Oren.npz keys.json
All positions and contact bounds are metres, turns in degrees.
"""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial.transform import Rotation


def deform(d, rotation):
    joint = d['pivot'].astype(float)
    bind = np.repeat(np.eye(4)[None],len(joint),axis=0)
    for i, par in enumerate(d['parent']):
        bind[i,:3,:3] = rotation[i]
        if par >= 0:
            bind[i,:3,3] = joint[i]-joint[par]
            bind[i] = bind[par]@bind[i]
    pivot = bind[:,:3,3].copy()
    bind[:,:3,3] -= np.einsum('ijk,ik->ij',bind[:,:3,:3],joint)
    skin = np.einsum('ik,ikmn->imn',d['weight']/255.,bind[d['joint'],:3])
    p = np.einsum('ijk,ik->ij',skin,np.c_[d['p'],np.ones(len(skin))])
    return p,pivot,bind[:,:3,:3]


def check(packet,table):
    with np.load(packet,allow_pickle=False) as data:
        d = {k:data[k] for k in data.files}
    seq = json.loads(Path(table).read_text())
    assert list(seq) == ['Wait','Raise','Listen','Touch','Shut','Ease','Check','Step','Plant']
    names = d['bones'].tolist()
    assert all(set(r)<=set(names) for r in seq.values())
    turns = [Rotation.from_rotvec([r.get(k,[0]*3) for k in names],degrees=True) for r in seq.values()]
    assert np.allclose(turns[0].as_matrix(),turns[-1].as_matrix())
    support = (d['p'][:,2]==0) & (d['p'][:,1]>0)
    left = (d['p'][:,2]==0) & (d['p'][:,1]<0)
    max_slip = 0.
    count = 0
    for i,(start,end) in enumerate(zip(turns,turns[1:])):
        key = list(seq)[i]
        increment = (start.inv()*end).as_rotvec()
        for k in range(9):
            rot = start*Rotation.from_rotvec(increment*(k/8))
            p,joint,axis = deform(d,rot.as_matrix())
            count += 1
            assert p[:,2].min()>=-1.e-6
            max_slip = max(max_slip,np.linalg.norm(p[support]-d['p'][support],axis=1).max())
            if key not in ('Check','Step') or (key=='Check' and k==0) or (key=='Step' and k==8):
                assert np.max(abs(p[left,2])) < .00004
            if key=='Step' and k==0:
                assert p[left,2].min()>.025
            # Bound even the corners outside the guard if a triangle reaches
            # its near edge. The working patch is inside the bevels.
            q = p[d['tri']]
            assert q[q[:,:,0].max(axis=1)>=.532,:,2].min(initial=3.) >= 1.075-1.e-5
            if key=='Touch':
                right = (d['surface']==0)&(d['p'][:,1]>.33)
                idx = np.argmin(np.where(right,p[:,2],np.inf))
                x,y,z = p[idx]
                assert .540<x<.607 and .1<y<.25 and abs(z-1.075)<1.e-5
                assert names[d['joint'][idx,0]] in ('middle_02_r','middle_03_r')
                assert np.linalg.norm(p[idx]-joint[names.index('middle_03_r')])<.010
                assert axis[names.index('head'),2,0]<-.39
                assert joint[names.index('upperarm_r'),0]>.065
                if k==0:
                    print('middle knuckle',idx,p[idx])
            if key=='Check' and k==0:
                assert abs(axis[names.index('pelvis'),1,0])>.07
    print(count,'samples including repeated endpoints; support slip',max_slip)
    assert max_slip < .0001
    print('rail contact, head dip, hip turn, step and plant PASS')


if __name__=='__main__':
    check(*sys.argv[1:])
