"""Sweep both upper sleeves past the seven coat and bib fastenings.

Usage: check_iri_yoke.py TRACE SK_Iri.bin. Use the same motion trace as
check_iri_task, or a denser posed trace including gaze. The sewn overlap of
the soft shoulder into the coat is not a hard metal fastening.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_baker import unpack, skin
from check_neri_contact import Tree


def check(trace, worker):
    rows = np.loadtxt(trace)
    assert len(rows) >= 361 and rows.shape[1] in (195, 198) and np.isfinite(rows).all()
    assert np.allclose(rows[:, 0], np.linspace(0., 1., len(rows)), atol=1.e-12, rtol=0.)
    d = unpack(worker)
    j = d['joint'][:, 0]
    sleeves = np.isin(j, (14, 15))
    hardware = (d['surface'] == 4) & (d['p'][:, 2] > 1.10) & np.isin(j, (3, 4, 9, 10))
    active = sleeves | hardware
    # Keep bind pivots and parents intact, remap only the vertex channels.
    subset = {name: d[name][active] for name in ('p', 'weight', 'joint')}
    for key in ('pivot', 'parent'):
        subset[key] = d[key]
    f = d['tri']
    index = np.cumsum(active)-1
    tri = index[f[active[f].all(1)]]
    sleeve_faces = tri[sleeves[active][tri].all(1)]
    studs = tri[hardware[active][tri].all(1)]
    rest = subset['p'].astype(float)
    points = np.unique(studs)
    groups = cKDTree(rest[points])
    n, which = connected_components(groups.sparse_distance_matrix(groups, .009, output_type='coo_matrix'), directed=False)
    ids = np.full(len(rest), -1)
    ids[points] = which
    assert n == 7 and (np.bincount(which) > 40).all(), ('missing metalwork', np.bincount(which))
    assert np.all(np.ptp(ids[studs], axis=1) == 0) and len(sleeve_faces) > 2900
    centers = np.array([rest[ids == k].mean(0) for k in range(n)])
    print('Fastenings, bind mm:', (1000*centers).round(2).tolist())
    arm = Tree(rest, sleeve_faces)
    brass = Tree(rest, studs)
    assert arm.against(brass)[0] == 0, 'metal already inside a sleeve at rest'
    collisions = []
    for frame, row in enumerate(rows):
        p, _, _ = skin(subset, row[12:195].reshape(61, 3))
        count, i, k = arm.move(p).against(brass.move(p))
        if count:
            side = int(subset['joint'][arm.t[i, 0], 0])
            collisions.append((frame, side, int(ids[brass.t[k, 0]]), count))
    if collisions:
        hit = np.array(collisions)
        starts = np.flatnonzero(np.diff(hit[:, 0]) > 1)+1
        print('Contacts by frame, sleeve and fastener:',
              [(int(a[0, 0]), int(a[-1, 0]), np.unique(a[:, 1:3], axis=0).tolist()) for a in np.split(hit, starts)])
    print(len(rows), 'poses;', len(collisions), 'with a sleeve crossing metal', flush=True)
    assert not collisions, 'the stud cuts the moving sleeve'


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
