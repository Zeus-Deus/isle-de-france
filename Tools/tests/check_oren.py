"""CPU check of the runtime trace against the shipped skin and actual post faces.

check_oren.py Oren.npz keys.json reference.json SM_Undercroft.bin POST_DIR TRACE
Write TRACE with check_oren.cc. POST_DIR is the output of checkpost.py or a
joined Assets library. The pose studies are QA inputs only. Distances in m.
"""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation

sys.path[:0] = [str(Path(__file__).resolve().parent),
                str(Path(__file__).resolve().parents[1]/'expedition')]
from check_lockkeeper_pose import deform
from assets import load as read_mesh


ORIGIN = np.array([106.69, 2.36, -3.52150])
YAW = np.array([-1., -1., 1.])
LOW = np.array([105.87, 1.60, -3.54])
HIGH = np.array([107.68, 3.54, -1.06])


def bounds(p):
    assert np.isfinite(p).all() and (p.min(0) >= LOW).all() and (p.max(0) <= HIGH).all()


def meets(a, b):
    # Separating axes for corresponding triangles. Include the in-plane
    # edge normals (coplanar case); no vertex-inside assumption.
    e, f = np.roll(a, -1, 1)-a, np.roll(b, -1, 1)-b
    n = np.cross(e[:, 0], e[:, 1])[:, None]
    m = np.cross(f[:, 0], f[:, 1])[:, None]
    axes = np.concatenate((n, m, np.cross(n, e), np.cross(m, f),
                           np.cross(e[:, :, None], f[:, None]).reshape(-1, 9, 3)), axis=1)
    x, y = a@axes.transpose(0, 2, 1), b@axes.transpose(0, 2, 1)
    return ((x.min(1) <= y.max(1)) & (y.min(1) <= x.max(1))).all(1)


class Tree:
    def __init__(self, faces):
        lo, hi = faces.min(1), faces.max(1)
        self.low, self.high = lo.min(0), hi.max(0)
        self.children = []
        if len(faces) > 24:
            axis = np.argmax(self.high-self.low)
            ids = np.argsort((lo+hi)[:, axis])
            self.children = [Tree(faces[i]) for i in np.array_split(ids, 2)]
        else:
            self.faces, self.lo, self.hi = faces, lo, hi

    def verify(self, skin, lo, hi, ids):
        ids = ids[((hi[ids] >= self.low) & (lo[ids] <= self.high)).all(1)]
        if not len(ids):
            return 0
        if self.children:
            return sum(c.verify(skin, lo, hi, ids) for c in self.children)
        i, j = np.nonzero(((hi[ids, None] >= self.lo) & (lo[ids, None] <= self.hi)).all(2))
        if len(i):
            clash = meets(skin[ids[i]], self.faces[j])
            assert not clash.any(), ('post penetration at skin faces', ids[i[clash]][:8])
        return len(i)


def distance(point, faces):
    # Point to the entire triangle, including edges and vertices.
    p = faces-point
    e = np.roll(p, -1, 1)-p
    t = np.clip(-(p*e).sum(2)/np.maximum((e*e).sum(2), 1.e-25), 0., 1.)
    rim = np.linalg.norm(p+t[:, :, None]*e, axis=2).min(1)
    n = np.cross(e[:, 0], e[:, 1])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1.e-25)
    inside = (np.einsum('ijk,ik->ij', np.cross(p, e), n) >= 0.).all(1)
    return np.where(inside, np.abs((p[:, 0]*n).sum(1)), rim)


def support(floor, xy):
    # Highest upward-facing flag at each pad; do not assume a nominal Z.
    a, b, c = floor.transpose(1, 0, 2)
    e, f = b-a, c-a
    det = e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]
    d = xy[:, None]-a[:, :2]
    u = (d[..., 0]*f[:, 1]-d[..., 1]*f[:, 0])/det
    v = (e[:, 0]*d[..., 1]-e[:, 1]*d[..., 0])/det
    ok = (u >= 0.) & (v >= 0.) & (u+v <= 1.)
    return np.where(ok, a[:, 2]+u*e[:, 2]+v*f[:, 2], -np.inf).max(1)


def post(folder):
    path = folder/'manifest.json'
    assert path.is_file(), 'missing checking post library'
    entry, = [v for v in json.loads(path.read_text())['meshes'] if v['name'] == 'SM_FreightPost']
    assert entry['mat'] == 'M_SurveyMetal' and not entry['collision']
    v, t = read_mesh(folder/entry['file'])
    assert np.isfinite(v).all() and len(t) < 31000 and t.max() < len(v)
    assert len(np.unique(t)) == len(v)
    a, b, c = v[t, :3].astype(float).transpose(1, 0, 2)
    assert (np.einsum('ij,ikj->ik', np.cross(b-a, c-a), v[t, 3:6]) > 0.).all()
    bounds(v[:, :3])
    print('post', len(v), len(t), v[:, :3].min(0), v[:, :3].max(0))
    return ((v[:, :3]-ORIGIN)*YAW)[t]


def check(packet, keys, reference, rock, folder, trace):
    faces = post(folder)
    tree = Tree(faces)
    with np.load(packet, allow_pickle=False) as data:
        d = dict(data)
    with trace.open() as f:
        labels = f.readline().split()
        rows = np.loadtxt(f)
    assert d['bones'].tolist() == labels[::2]
    assert np.array_equal(d['parent'], np.array(labels[1::2], int))
    assert np.all(d['weight'].sum(1) == 255)
    assert rows.shape[1] == 193 and set(rows[:, 0]) == {0., 1., 2.}
    assert np.all(rows[:, 6:9] == ORIGIN) and np.all(rows[:, 9] == 180.)
    # The last Park and first Check on a new arrival share a timestamp.
    edges = np.flatnonzero(np.diff(rows[:, 1]) <= 0.)
    assert len(edges) == 3 and np.all(rows[edges, 3] == 0) and np.all(rows[edges+1, 3] == 1)
    assert np.array_equal(rows[edges, 1], rows[edges+1, 1])
    assert np.array_equal(rows[edges, 10:], rows[edges+1, 10:])
    ref = json.loads(reference.read_text())
    study = json.loads(keys.read_text())
    names = d['bones'].tolist()
    assert np.allclose(d['pivot'], [ref['pivots'][n] for n in names], rtol=0., atol=1.e-7)
    turns = {s: np.array([a.get(n, [0.]*3) for n in names]) for s, a in study.items()}
    v, t = read_mesh(rock)
    floor = v[t, :3].astype(float)
    good = ((floor.max(1) >= LOW) & (floor.min(1) <= HIGH)).all(1)
    floor = floor[good]
    floor = floor[np.cross(floor[:, 1]-floor[:, 0], floor[:, 2]-floor[:, 0])[:, 2] > 1.e-10]
    pads = d['p'][:, 2] == 0.
    right = d['p'][pads, 1] > 0.
    contact = ref['keys']['Touch']['timber']
    line = ref['keys']['Check']['line']
    x, z = ref['line_xz']
    r = ref['line_radius']
    # The rail must be a broad horizontal section, not the top of a nail;
    # the small line must be part of the installed cylinder, not a proxy.
    rail = faces[(abs(faces[:, :, 2]-1.075) < .00008).all(1)]
    cord = faces[(abs(np.hypot(faces[:, :, 0]-x, faces[:, :, 2]-z)-r) < .00008).all(1)]
    cord = cord[cord[:, :, 1].min(1) > -.450001]  # exclude the bend around the wheel
    assert np.ptp(rail[:, :, 1]) > .6 and np.ptp(rail[:, :, 0]) > .05
    assert np.ptp(cord[:, :, 1]) > .36
    print('section faces, rail/cord', len(rail), len(cord))
    # Positive controls: moving a real contact face just 0.25 mm into its
    # support must trip the same intersection predicate used for the sweep.
    for key, index, shift, surface in [
        ('Touch', np.flatnonzero((d['tri'] == contact['vertex']).any(1)), [0., 0., -.00025], rail),
        ('Check', [line['thumb']['triangle']], [.00025, 0., 0.], cord),
        ('Check', [line['index']['triangle']], [0., 0., .00025], cord),
    ]:
        p, _, _ = deform(d, Rotation.from_rotvec(turns[key], degrees=True).as_matrix())
        a = p[d['tri'][index]]+shift
        i, j = np.nonzero(((a.max(1)[:, None] >= surface.min(1)) &
                           (a.min(1)[:, None] <= surface.max(1))).all(2))
        assert len(i) and meets(a[i], surface[j]).any(), ('insensitive contact test', key)
    metrics = dict(tests=0, slip=0., sink=0., lift=0.)
    hits = []

    def one(a, tag, hand='', plant=True):
        p, j, axis = deform(d, Rotation.from_rotvec(a, degrees=True).as_matrix())
        bounds(ORIGIN+p*YAW)
        assert p[:, 2].min() >= -.000001
        sole = p[pads]
        height = sole[:, 2]+ORIGIN[2]-support(floor, ORIGIN[:2]-sole[:, :2])
        locked = right | plant
        slip = np.linalg.norm(sole[locked]-d['p'][pads][locked], axis=1).max()
        assert slip < .0001 and height.min() > -.002 and height[locked].max() < .00005, tag
        metrics['slip'] = max(metrics['slip'], float(slip))
        metrics['sink'] = max(metrics['sink'], float(-height.min()))
        metrics['lift'] = max(metrics['lift'], float(sole[~right, 2].min()))
        q = p[d['tri']]
        try:
            metrics['tests'] += tree.verify(q, q.min(1), q.max(1), np.arange(len(q)))
        except AssertionError as error:
            raise AssertionError((tag, str(error))) from None
        if hand == 'right':
            pt = p[contact['vertex']]
            assert np.linalg.norm(pt-contact['pos']) < 1.e-6
            gap = distance(pt, rail).min()
            assert 0. < gap < .00008
            hits.append([gap, 0., 0.])
        if hand == 'left':
            gaps = []
            for finger in ('thumb', 'index'):
                info = line[finger]
                pt = np.array(info['surface_point'])
                assert distance(pt, q[[info['triangle']]])[0] < 1.e-6
                gaps.append(distance(pt, cord).min())
            assert min(gaps) > 0. and max(gaps) < .0001
            hits.append([0., *gaps])
        return j, axis

    for s, a in turns.items():
        hand = 'right' if s in ('Touch', 'Shut') else 'left' if s == 'Check' else ''
        j, axis = one(a, s, hand, s != 'Step')
        assert np.allclose(axis@axis.transpose(0, 2, 1), np.eye(3), atol=1.e-9)
        for side in ('l', 'r'):
            for label, bone in [('shoulder', 'upperarm'), ('eye', 'eye'), ('wrist', 'hand')]:
                b = names.index(bone+'_'+side)
                assert np.linalg.norm(j[b]-ref['keys'][s][side][label]) < 1.e-6
    assert metrics['lift'] > .04
    # Runtime landmarks on both loads. Compare all local rotations including
    # every ancestor and both eyes, allowing only sampling-time quantisation.
    for load in (1, 2):
        group = rows[rows[:, 0] == load]
        for s, time in [('Raise', -1.10), ('Listen', -.62), ('Touch', -.17), ('Shut', 0.),
                        ('Ease', 1.27), ('Check', 3.), ('Step', 4.09)]:
            target = time*(6.85/6.2 if time < 0 and load == 2 else 1.)
            row = group[np.argmin(abs(group[:, 2]-target))]
            assert abs(row[2]-target) <= .011 and abs(row[10:].reshape(-1, 3)-turns[s]).max() < .09, s
    counts = np.zeros((3, 2), int)
    for row in rows:
        load, clock, t = row[:3]
        hand = ''
        if load and -.15 <= t <= .25:
            hand = 'right'
            counts[int(load), 0] += 1
        if load and 2.75 <= t <= 3.35:
            hand = 'left'
            counts[int(load), 1] += 1
        one(row[10:].reshape(-1, 3), clock, hand, not 3.36 < t < 4.85)
    assert np.all(counts[1:] >= 18) and metrics['tests'] > 0
    print('loaded hold samples (rail, line)', counts[1:].tolist())
    print('max witness gaps mm (middle, thumb, index)', np.max(hits, axis=0)*1000)
    print('skin/post triangle pairs and sole extrema m', metrics)
    print(len(turns), 'keys,', len(rows), 'runtime poses PASS')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
