"""Offline rehearsal: INPUT_ART GENERATED_ART POSE_TABLE [CUT_TABLE].

Save check_senn_task stdout as POSE_TABLE, then run with argument cuts for
CUT_TABLE. Both runs use the real FShares, not a reconstruction of its curve.
"""
from pathlib import Path
from itertools import chain
import sys
import numpy as np
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation


def packet(path):
    assert path.is_file(), f'Missing built prop or court geometry: {path.name}'
    magic, n, m, flags = map(int, np.fromfile(path, '<u4', 4))
    assert magic == 0x314d5349 and n and m and not flags
    assert path.stat().st_size == 16+72*n+12*m
    v = np.fromfile(path, '<f4', n*18, offset=16).reshape(n, 18)
    t = np.fromfile(path, '<u4', m*3, offset=16+72*n).reshape(m, 3)
    assert np.isfinite(v).all() and t.max() < n
    return v[:, :3].astype(float), t


def main(court, art, table, cuts=None):
    with np.load(court/'Senn.npz', allow_pickle=False) as data:
        d = dict(data)
    assert d['bones'][21] == 'hand_l' and len(d['p']) == 63926
    v, tri = packet(art/'SM_SampleCup.bin')
    assert len(tri) < 30000
    # The gauge must actually have a mouth and an open heel.
    assert not len(ray(np.array([-.3502, 0., -.32]), np.array([-.3502, 0., -.43]), v[tri]))
    a = np.loadtxt(table)
    assert a.shape == (1441, 194) and np.isfinite(a).all()
    r = Rotation.from_rotvec(a[:, 8:11], degrees=True).as_matrix()
    wet = packet(court/'SM_GaugePond.bin')[0]
    for i in [0, 1080, 1440]:
        cup = v @ r[i].T + a[i, 5:8]
        if i == 1080:
            assert a[i, 1] == 1 and cup[:, 2].min() < wet[:, 2].min()-.022
        else:
            assert cup[:, 2].min() > wet[:, 2].max()+.075


    audit(d, a, r, v)
    sight(court, d, a)
    charge = packet(court/'SM_Charge.bin')[0]
    stroke(a, r, v, wet, charge)
    if cuts is not None:
        recovery(cuts, v, charge)
    wardrobe(court, d, a, r, v, tri)


def grip(c, groups, planes):
    # Swept flat sides, not nearest vertex distances; restrict to the measured
    # cylindrical land. Outside distance by support plane is conservative.
    distance = planes.max(1)*1000
    pads = []
    for i in [21, 51, 27, 33, 45, 39]:
        use = np.where((groups == i) & (c[:, 2] > -.054) & (c[:, 2] < .067))[0]
        pads.append(use[distance[use].argmin()])
    theta = np.sort(np.rad2deg(np.arctan2(c[pads, 1], c[pads, 0])))
    return distance[pads], 360-np.diff(np.r_[theta, theta[0]+360]).max(), np.ptp(c[pads, 2])*1000, pads


def fk(d, angles, root):
    local = Rotation.from_rotvec(angles, degrees=True).as_matrix()
    r = np.empty_like(local)
    t = np.empty((len(local), 3))
    for i, par in enumerate(d['parent']):
        if par == -1:
            r[i], t[i] = np.diag([-1., -1., 1.]), root
        else:
            r[i] = r[par] @ local[i]
            t[i] = t[par]+r[par] @ (d['pivot'][i]-d['pivot'][par])
    return r, t


def apply(d, idx, r, t):
    j = d['joint'][idx]
    return np.einsum('ij,ijk->ik', d['weight'][idx]/255., t[j]+np.einsum(
        'ijkl,ijl->ijk', r[j], d['p'][idx, None]-d['pivot'][j]))


def audit(d, a, r, v):
    group = d['joint'][np.arange(len(d['p'])), d['weight'].argmax(1)]
    left = np.flatnonzero((group >= 21) & (group < 53) & (group % 2 == 1))
    land = v[(v[:, 2] > -.056) & (v[:, 2] < .069)]
    assert np.ptp(land[:, 2]) > .12 and np.linalg.norm(land[:, :2], axis=1).max() < .018
    hull = ConvexHull(np.unique(land[:, :2], axis=0)).equations
    local_ids = np.full(len(group), -1)
    local_ids[left] = np.arange(len(left))
    faces = local_ids[d['tri']]
    faces = faces[(faces >= 0).all(1)]
    separation = []
    values = []
    opposition = []
    for i, row in enumerate(a):
        rot, piv = fk(d, row[11:].reshape(-1, 3), row[2:5])
        c = (apply(d, left, rot, piv)-row[5:8]) @ r[i]
        planes = c[:, :2] @ hull[:, :2].T + hull[:, 2]
        gaps, arc, span, pads = grip(c, group[left], planes)
        # For each whole hand triangle require at least one separating side
        # of the actual extruded land polygon. Caps and collars checked by SAT.
        sides = np.minimum(np.minimum(planes[faces[:, 0]], planes[faces[:, 1]]), planes[faces[:, 2]])
        separation.append(sides.max(1).min()*1000)
        opposition.append(cKDTree(c[group[left] == 51]).query(c[group[left] == 27])[0].min()*1000)
        if i == 0:
            fixed = pads
            first = c[fixed]
        slip = np.linalg.norm(c[fixed]-first, axis=1).max()*1000
        values.append([*gaps, arc, span, slip])
    values = np.asarray(values)
    print('whole triangle land separation lower bound mm', min(separation))
    assert min(separation) > .03, 'no survey conversion allowance'
    print('palm thumb index middle ring small mm, arc deg, span and drift mm')
    print('min', values.min(0), 'max', values.max(0), 'stroke', values[1080])
    assert values[:, :6].min() >= 0 and values[:, :6].max() < .65
    assert values[1080, :6].max() < .32, 'No firm wrap at the stroke'
    assert values[:, 6].min() > 185 and values[:, 7].min() > 65
    assert values[:, 8].max() < .8
    print('thumb/index nearest vertex pair mm', min(opposition), max(opposition))
    assert max(opposition) < 3.5, 'open grip'


def ray(o, target, triangles):
    direction = target-o
    a, b, c = triangles.transpose(1, 0, 2)
    e, f = b-a, c-a
    h = np.cross(direction, f)
    det = (e*h).sum(1)
    use = np.abs(det) > 1.e-10
    den = np.where(use, det, 1.)
    q = np.cross(o-a, e)
    x, y = ((o-a)*h).sum(1)/den, q @ direction/den
    t = (f*q).sum(1)/den
    return t[use & (x >= 0) & (y >= 0) & (x+y <= 1) & (t > 0) & (t < 1)]


def sight(court, d, a):
    walls = []
    for name in ['Clockwork', 'Headworks', 'MeasureStreet']:
        v, tri = packet(court/f'SM_{name}.bin')
        q = v[tri]
        walls.append(q[((q.max(1) >= [101., -6.4, 1.36]) &
                        (q.min(1) <= [106.9, -4.37, 2.03])).all(1)])
    q = np.vstack(walls)
    results = []
    for index in sorted(set(range(0, 1441, 24)) | set(range(1010, 1210, 10))):
        row = a[index]
        _, j = fk(d, row[11:].reshape(-1, 3), row[2:5])
        points = [j[59], j[60], j[21], row[5:8]]
        results.append([int(bool(len(ray(np.array(view), b, q)))) for view in
                        [(101.38, -6.32, 1.94), (104.75, -5.6, 1.94)] for b in points])
    print('static court ray blockers at entrance and bench / eyes, wrist, grip:',
          len(results), np.sum(results, axis=0))
    assert np.sum(results) == 0


def stroke(a, r, v, wet, charge):
    # The complete cup vs. the *highest* point of the displaced load. Even
    # an offset rim, shank or rivet below that bound would fail this check.
    low = np.array([(v @ m[2]).min() for m in r])+a[:, 7]
    margin = low-(charge[:, 2].max()-.212*a[:, 1])
    heel = a[:, 5:8]+r @ [-.3502, 0., -.4015]
    target = a[:, 5:8]+r @ [-.3502, 0., -.345]
    surf = wet[:, 2].mean()
    immersed = a[low < surf, 0]
    rim = v[(v[:, 2] > -.345) & (v[:, 0] < -.31) & (np.abs(v[:, 1]) > .02)]
    rim_z = (rim @ r[1080].T+a[1080, 5:8])[:, 2]
    speed = np.linalg.norm(np.diff(heel, axis=0)*120, axis=1)
    accel = np.linalg.norm(np.diff(heel, n=2, axis=0)*14400, axis=1)
    print('min load clearance m', margin.min(), 'stroke clearance', margin[1080],
          'wet interval', immersed[[0, -1]], 'low', low.min(), 'rim z', rim_z.min(), rim_z.max())
    print('rim centre targets (hold, stroke, read)', target[[0, 1080, 1266]])
    print('peak m/s and m/s^2', speed.max(), accel.max())
    assert np.allclose(a[:, 0], np.arange(len(a))/120) and np.ptp(a[:, 2:5], axis=0).max() == 0
    assert margin.min() > .025 and rim_z.min() < surf < rim_z.max()
    assert 8.1 < immersed[0] < 9 < immersed[-1] < 10 and abs(low[1080]-low.min()) < .003
    assert speed.max() < .55 and accel.max() < 7., 'double-eased impact'
    assert np.linalg.norm(heel[-1]-heel[0]) < 1.e-8 and np.ptp(r[:, 2, 0]) > .19


def recovery(table, v, charge):
    data = np.loadtxt(table)
    assert data.shape == (960*109, 9)
    assert np.array_equal(data[:, 0], np.repeat(np.arange(120, 1080), 109))
    assert np.array_equal(data[:, 1], np.tile(np.arange(109), 960))
    r = Rotation.from_rotvec(data[:, 6:9], degrees=True).as_matrix()
    heel = (data[:, 3:6]+r @ [-.3502, 0., -.4015]).reshape(-1, 109, 3)
    speed = np.linalg.norm(np.diff(heel, axis=1)*120, axis=2).max()
    accel = np.linalg.norm(np.diff(heel, n=2, axis=1)*14400, axis=2).max()
    # The minimum of a linear functional is on the hull.
    hull = v[ConvexHull(v).vertices]
    low = np.concatenate([(batch @ hull.T).min(1) for batch in np.array_split(r[:, 2], 100)])
    gap = low+data[:, 5]-(charge[:, 2].max()-.212*data[:, 2])
    print('960 supply cuts / least clearance m, peak m/s and m/s^2 after stop',
          gap.min(), speed, accel)
    assert gap.min() > .025 and speed < .85 and accel < 12


def boxes(q, lo, hi):
    return ((q.max(1) >= lo) & (q.min(1) <= hi)).all(1)


def overlaps(a, b):
    # Separating axes for corresponding triangle pairs including coplanar
    # edges. No adjacency rejection here: only the self-check knows seams.
    e, f = np.roll(a, 1, 1)-a, np.roll(b, 1, 1)-b
    u, v = np.cross(e[:, 0], e[:, 1]), np.cross(f[:, 0], f[:, 1])
    axes = [u, v]
    for i in range(3):
        axes.extend(np.cross(e[:, i], f[:, j]) for j in range(3))
        axes.extend((np.cross(e[:, i], u), np.cross(f[:, i], v)))
    keep = np.arange(len(a))
    for axis in axes:
        if not len(keep):
            break
        n = axis[keep]
        x = np.einsum('ijk,ik->ij', a[keep], n)
        y = np.einsum('ijk,ik->ij', b[keep], n)
        tol = 1.e-10*np.linalg.norm(n, axis=1)
        keep = keep[(x.min(1) <= y.max(1)+tol) & (y.min(1) <= x.max(1)+tol)]
    return keep


def crossings(q, r, welded=None):
    # Keep original face IDs so a new crossing can't replace a bind crossing.
    ii = np.nonzero(boxes(q, r.min((0, 1)), r.max((0, 1))))[0]
    if not len(ii):
        return set()
    jj = np.nonzero(boxes(r, q[ii].min((0, 1)), q[ii].max((0, 1))))[0]
    if not len(jj):
        return set()
    lo, hi = q[ii].min(1), q[ii].max(1)
    center, radius = (lo+hi)*.5, (hi-lo)*.5
    lo, hi = r[jj].min(1), r[jj].max(1)
    mid, half = (lo+hi)*.5, (hi-lo)*.5
    levels = np.floor(np.log2(half.max(1)+1.e-10))
    hits = set()
    for level in np.unique(levels):
        subset = np.flatnonzero(levels == level)
        tree = cKDTree(mid[subset])
        lists = tree.query_ball_point(center, radius.max(1)+2**(level+1), p=np.inf)
        s = np.repeat(np.arange(len(ii)), list(map(len, lists)))
        if not len(s):
            continue
        d = subset[np.fromiter(chain.from_iterable(lists), int, count=len(s))]
        ok = (abs(center[s]-mid[d]) <= radius[s]+half[d]+1.e-10).all(1)
        i, j = ii[s[ok]], jj[d[ok]]
        if welded is not None:
            ok = (i < j) & ~(welded[i, :, None] == welded[j, None, :]).any((1, 2))
            i, j = i[ok], j[ok]
        use = overlaps(q[i], r[j])
        hits.update(zip(i[use].tolist(), j[use].tolist()))
    return hits


def support(p, floor, root_y):
    floor = floor[boxes(floor, p.min(0)-.02, p.max(0)+.02)]
    for side in (-1, 1):
        sole = p[(p[:, 2] < .3201) & ((p[:, 1]-root_y)*side > 0)]
        gaps = []
        for point in sole:
            t = ray(point+[0, 0, .02], point-[0, 0, .03], floor)
            gaps.append(t.min()*50-20)
        print('sole samples, nearest and median floor gap mm', len(sole), min(gaps), np.median(gaps))
        assert 0 <= min(gaps) < 1 and np.median(gaps) < 2


def wardrobe(court, d, a, r, v, tri):
    # Exposed forearms are one skin island each. Keep the actual buried cuff
    # joins and compare their exact face pairs, not all garment/garment seams.
    t, bind = d['tri'], d['p']
    _, first, ids = np.unique(bind, axis=0, return_index=True, return_inverse=True)
    ids = ids.ravel()
    group = d['joint'][np.arange(len(bind)), d['weight'].argmax(1)]
    arms = ((group[t] >= 19) & (group[t] <= 52)).all(1) & (d['surface'][t[:, 0]] == 0)
    assert arms.sum() == 7172
    assert (d['weight'].sum(1) == 255).all()
    joints = np.arange(len(bind))
    base = crossings(bind[t[arms]], bind[t[~arms]])
    print('bind skin/cuff face pairs', len(base))
    assert len(base) == 196
    solids = []
    for name in ['Clockwork', 'Headworks', 'MeasureStreet', 'Reed']:
        verts, indices = packet(court/f'SM_{name}.bin')
        q = verts[indices]
        solids.append(q[boxes(q, [105.65, -5.7, .28], [107.2, -4.37, 2.15])])
    wall = np.vstack(solids)
    times = sorted(set(range(0, 1441, 72)) | {960, 1038, 1047, 1055, 1065, 1079,
                                                   1080, 1081, 1111, 1140, 1162, 1200, 1266, 1320, 1439})
    widest = 0.
    extent = []
    for i in times:
        row = a[i]
        rot, piv = fk(d, row[11:].reshape(-1, 3), row[2:5])
        p = apply(d, joints, rot, piv)
        assert np.max(abs(p-p[first[ids]])) < 1.e-7
        if i == 0:
            support(p, solids[2], row[3])
            feet = p[bind[:, 2] < .17]
        assert np.array_equal(feet, p[bind[:, 2] < .17])
        cup = v @ r[i].T+row[5:8]
        assert p[:, 1].max() < -4.37 and p[:, 0].min() > 106.1
        extent.append([cup[:, 0].min(), cup[:, 1].min(), cup[:, 1].max(), p[:, 1].max()])
        # All jets and witness targets end south of -5.06. The register
        # and knock reed are north of -4.37; the player stays west of 105.24.
        assert cup[:, 0].min() > 105.24 and cup[:, 1].min() > -5.06 and cup[:, 1].max() < -4.37
        target = row[5:8]+r[i] @ [-.3502, 0., -.345]
        assert not len(ray(piv[60], target, wall)), ('rim behind court', i)
        assert not crossings(cup[tri], p[t]), ('hand/tool', i)
        assert not crossings(cup[tri], wall), ('tool/works', i)
        assert not crossings(p[t], wall), ('worker/works', i)
        skin = p[t[arms]]
        assert not crossings(skin, skin, ids[t[arms]]), ('arm fold', i)
        assert crossings(skin, p[t[~arms]]) == base, ('skin/cloth', i)
        delta = np.diff(piv[[14, 19, 21]], axis=0)
        lengths = np.linalg.norm(delta, axis=1)
        assert np.allclose(lengths, np.linalg.norm(np.diff(d['pivot'][[14, 19, 21]], axis=0), axis=1))
        widest = max(widest, np.linalg.norm(row[11+21*3:14+21*3]))
    print('tool west, south, north / worker north', *np.min(extent, axis=0)[:2], *np.max(extent, axis=0)[2:])
    print('SAT frames', len(times), 'wrist local degrees max', widest,
          'fixed arm lengths', lengths, 'seam duplicates', len(ids)-len(first))
    assert widest < 22


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))