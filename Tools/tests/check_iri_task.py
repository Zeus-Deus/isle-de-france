"""CPU contact test: check_iri_task.py TRACE SK_Iri.bin ART_DIRECTORY.

TRACE is stdout from check_iri_task.cc. Measures metres on the reopened
WRK1, not the fitting object. Does not require the editor or engine assets.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_baker import unpack, skin
from check_neri_contact import Tree
from check_oren import distance, support
from assets import load


def top_faces(tree, low, high):
    p = tree.p[tree.t]
    up = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])[:, 2] > 1.e-10
    return p[up & (p.max(1) >= low).all(1) & (p.min(1) <= high).all(1)]


def regions(d):
    # Dominant-bone regions. Exclude the sewn shoulder/coat join (already
    # overlapping in bind); keep the entire bib and the moving cuffs.
    j, f = d['joint'][:, 0], d['tri']
    hand = (j >= 21) & (j <= 52)
    arms = hand | np.isin(j, [19, 20])
    upper = np.isin(j, [14, 15])
    body = (j >= 1) & (j <= 10)
    apron = (d['surface'] == 2) & (d['uv'][:, 0] < .5) & (d['uv'][:, 1] > .5)
    tests = [('sleeves', arms, body), ('hands', hand, upper),
             ('face', arms | upper, (j >= 53) | np.isin(j, [13, 18])),
             ('bib and waist', upper, apron | (body & ~np.isin(j, [4, 9, 10]))),
             ('elbows', upper & (d['p'][:, 2] < 1.18), body),
             ('opposite arms', (arms & (j % 2 == 1)) | (j == 14),
              (arms & (j % 2 == 0)) | (j == 15)),
             ('boots', np.isin(j, [7, 11, 16]), np.isin(j, [8, 12, 17])),
             ('tips', np.isin(j, [27, 28, 33, 34, 39, 40, 45, 46, 51, 52]), np.isin(j, [21, 22]))]
    for i in [23, 29, 35, 41]:
        tests.append((str(i), (j >= i) & (j < i+6), hand & (j >= i+6)))

    def region(mask):
        faces = f[mask[f].all(1)]
        assert len(faces)
        return Tree(d['p'], faces)
    return [(name, region(a), region(b)) for name, a, b in tests]


def check(trace, worker, art):
    rows = np.loadtxt(trace)
    assert rows.shape == (361, 195) and np.isfinite(rows).all()
    assert np.allclose(rows[:, 0], np.linspace(0., 1., len(rows)), atol=1.e-12, rtol=0.)
    assert np.max(np.abs(np.diff(rows[:, 12:], axis=0))) < 7.
    d = unpack(worker)
    j, f = d['joint'][:, 0], d['tri']
    body = Tree(d['p'], f)
    pairs = regions(d)

    def mesh(name):
        v, tri = load(art/('SM_'+name+'.bin'))
        return Tree(v[:, :3], tri)
    oven, bench, wall, roof, floor, bread = map(mesh, (
        'BreadOven', 'OvenStock', 'RowSouth4', 'RowSoffit4', 'RowFlags4', 'MarkedLoaf'))
    flags = top_faces(floor, [98., -14., .30], [99.2, -13., .33])
    board = top_faces(bench, [98.54, -14.4, 1.21], [98.98, -13.66, 1.261])
    base = bread.p.copy()
    home = np.array([98.76, -14.15, 1.26])
    sole = d['p'][:, 2] == 0.
    flat = (base + home)[base[:, 2] == 0.]
    assert len(flat) > 10 and np.max(np.abs(support(board, flat[:, :2])-1.26)) < 1.e-6
    # Select skin witnesses only once. Following the same points prevents a
    # sliding grip from appearing to stay closed as new vertices come near.
    groups = [np.flatnonzero(j == k+i) for i in [0, 1] for k in [21, 51, 27, 33, 45, 39]]
    crust = base[bread.t]
    centers = cKDTree(crust.mean(1))

    def witnesses(local):
        out = []
        for ids in groups:
            # Witness distances are upper bounds. Use actual triangle faces,
            # not distances to a sphere, a convex hull or a nearest vertex.
            _, candidates = centers.query(local[ids], k=16)
            delta = distance(local[ids].repeat(16, 0)[:, None, :], crust[candidates.ravel()])
            v, h = divmod(int(delta.argmin()), 16)
            out.append((ids[v], candidates[v, h]))
        return np.array(out).T

    def grasp(local, pins):
        ids, faces = pins
        gap = distance(local[ids, None, :], crust[faces]).reshape(2, 6)
        assert gap.max() < .0003, ('open grip', gap)
        return gap

    def clean(a, b, label):
        hits, first, second = a.against(b)
        assert not hits, (label, time, hits, a.t[first], b.t[second])

    ankle = None
    pins = None
    gaps, shifts, floor_gap, ready, edge, arc, motion, strain, reach = [], [], [], [], [], [], [], [], []
    hand = (j >= 21) & (j <= 52)
    skin_ref = d['p'].astype(float)
    a, b = f.ravel(), f[:, [1, 2, 0]].ravel()
    lengths = np.linalg.norm(skin_ref[a]-skin_ref[b], axis=1)
    events = {}
    for index, row in enumerate(rows):
        time = row[0]*9.18
        root, yaw, at, turn = row[2:5], row[5], row[6:9], row[9:12]
        assert yaw == -90. and row[1] == int(.12 <= time < 8.88)
        rot = Rotation.from_rotvec(turn, degrees=True).as_matrix()
        worker_rot = Rotation.from_euler('z', yaw, degrees=True).as_matrix()
        p, joints, _ = skin(d, row[12:].reshape(61, 3))
        p = p @ worker_rot.T + root
        body.move(p)
        bread.move(base @ rot.T + at)
        clean(body, bread, 'loaf')
        for name, obj in [('oven', oven), ('stock', bench), ('wall', wall), ('soffit', roof), ('floor', floor)]:
            clean(body, obj, name)
            clean(bread, obj, name)
        for name, x, y in pairs:
            clean(x.move(p), y.move(p), name)
        if index % 5 == 0:
            ratio = np.linalg.norm(p[a]-p[b], axis=1)/lengths
            strain.append(np.quantile(ratio, [.005, .995]))
        # Whole silhouette versus the east edge of the visitor strip.
        edge.append(min(p[:, 0].min(), bread.p[:, 0].min())-98.06)
        if ankle is None:
            ankle = p[sole].copy()
            for i in [0, 1]:
                for front in [False, True]:
                    pad = sole & ((skin_ref[:, 1] > 0) == i) & ((skin_ref[:, 0] > 0) == front)
                    assert pad.sum() >= 4
                    z = p[pad]
                    floor_gap.extend(z[:, 2]-support(flags, z[:, :2]))
        assert np.max(np.abs(p[sole]-ankle)) < 1.e-6
        if index in [0, len(rows)-1]:
            for k in [39, 40, 45, 46]:
                digit = p[j == k]
                tip = digit[digit[:, 2].argmin()]
                ready.append(tip[2]-support(board, tip[None, :2])[0])
        local = (p-at) @ rot
        lifted = 2.28 < time < 7.02
        if lifted:
            assert bread.p[:, 2].min() > 1.26
            events.setdefault('lift', time)
        else:
            assert np.array_equal(at, home) and not turn.any()
            if time >= 7.02:
                events.setdefault('seat', time)
        motion.append((at+rot[:, 2]*.04)[2])
        if 4.14 <= time <= 5.54:
            assert rot[0, 2] > .75 and rot[2, 2] < -.25
        if 2.12 <= time <= 7.16:
            assert row[1]
            events.setdefault('closed', time)
            events['last grip'] = time
            wrist = (joints[21:23] @ worker_rot.T + root-at) @ rot
            if pins is None:
                pins = witnesses(local)
                bind = wrist.copy()
                try:
                    grasp(local-[0., 0., .03], pins)
                except AssertionError as error:
                    assert error.args[0][0] == 'open grip'
                    print('negative control: 30 mm loaf offset rejected')
                else:
                    raise AssertionError('unheld loaf accepted')
            gaps.append(grasp(local, pins))
            shifts.extend(np.linalg.norm(wrist-bind, axis=1))
            # Two opposing little fingers underneath the broadest section.
            low = local[pins[0][[5, 11]]]
            assert low[0, 0] < -.09 and low[1, 0] > .09 and low[:, 2].max() < .02
            arc.extend(np.linalg.norm(low[:, :2], axis=1))
        elif time < 1.42 or time > 7.81:
            # Bounding radius is conservative, unlike nearest-point samples.
            center = np.array([0., 0., .04])
            reach.append(np.linalg.norm(local[hand]-center, axis=1).min()-np.linalg.norm(base-center, axis=1).max())
    print('sampled events s', {k:float(v) for k,v in events.items()})
    assert events['closed'] < events['lift'] < events['seat'] < events['last grip']
    # A quiet, distinct give in the wrists before turning the loaf up.
    give = motion[109]-motion[118]
    print('weighing dip mm', give*1000)
    assert max(motion) > 1.54 and .028 < give < .045 and motion[128] > motion[109]
    assert min(floor_gap) >= -1.e-7 and max(floor_gap) < .00008
    assert min(ready) > 0 and max(ready) < .00015
    assert min(edge) > .33 and min(reach) > .006 and max(shifts) < .00001
    assert np.min(strain) > .49 and np.max(strain) < 1.6
    print('max palm thumb index middle ring pinky witness gaps per hand mm', (np.max(gaps, axis=0)*1000).round(4))
    print('wrist slip max mm', max(shifts)*1000, 'low contact radii mm', np.array([min(arc), max(arc)])*1000)
    print('floor max, ready max, released radial min, visitor edge min mm', np.array([max(floor_gap), max(ready), min(reach), min(edge)])*1000)
    print('edge strain p0.5/99.5', np.min(strain), np.max(strain))
    print(len(rows), 'samples;', len(gaps), 'opposed grips; no tested crossings')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    check(*map(Path, sys.argv[1:]))
