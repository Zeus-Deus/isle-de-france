"""Read-back of job-specific material and joint landmarks for both workers."""
from pathlib import Path
import sys
import numpy as np


def inspect(path):
    with np.load(path,allow_pickle=False) as d:
        p=d['p'];s=d['surface'];n=d['bones'].tolist();J=d['pivot'];w=d['weight'];j=d['joint'];t=d['tri']
    assert set(s)==set(range(8)), f'{path.stem}: missing material group {set(range(8))-set(s)}'
    assert len(t)<100_000
    assert np.all(np.bincount(j[w>0],minlength=len(n))[1:]>0)
    center=(J[n.index('eye_l')]+J[n.index('eye_r')])/2
    oral=p[s==6]-center
    assert np.all((oral[:,2]<-.04)&(oral[:,2]>-.09)&(abs(oral[:,1])<.032))
    assert .05 < np.linalg.norm(J[n.index('eye_l')]-J[n.index('eye_r')]) < .073
    assert p[(s==0)&(abs(p[:,1])<.16),0].max()>center[0]+.034
    for side in 'lr':
        hand=J[n.index('hand_'+side)]
        lower=J[n.index('lowerarm_'+side)]
        tip=J[n.index('index_03_'+side)]
        assert tip[0]>hand[0]>lower[0] and tip[2]<hand[2]<lower[2]
    if path.stem=='Senn':
        cuff=(s==4)&(p[:,1]<-.28)
        assert cuff.sum()>30 and (p[s==1,2].max()>center[2]+.11)
    if path.stem=='Neri':
        assert ((s==7)&(p[:,1]>.22)&(p[:,2]>.73)).sum()>200
        assert ((s==2)&(p[:,2]>center[2]+.023)).sum()>250
    print(path.stem, 'job, face, hand and material landmarks PASS')
    return p[:,2].max(),J[n.index('upperarm_r'),1]


if __name__=='__main__':
    art=Path(sys.argv[1] if len(sys.argv)>1 else 'art')
    h1,w1=inspect(art/'Senn.npz');h2,w2=inspect(art/'Neri.npz')
    assert h2>h1+.11 and w1>w2+.022
