"""Check both local exports against a joined Glass Turn library, in metres."""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'expedition'))
from assets import load

# Position, quarter turn, and standing eyes on the two legs of each elbow.
# Eye (not sole) interpolates .16 per .36, starting half a step before the nose.
SEATS = [((104.590, -13.244, -2.240), False,
          ((104.70, -11.30, -1.90), (106.30, -12.60, -1.50))),
         ((110.444, -13.365, -.840), True,
          ((108.10, -12.60, -.70), (108.46, -14.15, -.22))),
         ((101.370, -14.824, 1.570), False,
          ((103.86, -14.15, 1.94 - .08 - .16*.08/.36), (101.16, -13.24, 1.94)))]
EXIT = np.array([-.021, .046, .245])


def dot(a, b):
    return np.einsum('...i,...i->...', a, b)


def area(f):
    return np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0])


def streams(art, name):
    v, t = load(art / (name+'.bin'))
    assert np.isfinite(v).all() and t.max() < len(v) and np.unique(t).size == len(v)
    f = v[t, :3].astype(float)
    a = area(f)
    size = np.linalg.norm(a, axis=1)
    assert size.min() > 2e-8, (name, 'sliver', size.min(), f[size.argmin()])
    n, tangent = v[:, 3:6], v[:, 6:9]
    for unit in (n, tangent):
        assert np.allclose(dot(unit, unit), 1, atol=2e-6)
    assert np.abs(dot(n, tangent)).max() < 1e-4 and (abs(v[:, 9]) == 1).all()
    agreement = dot(n[t], (a/size[:, None])[:, None])
    assert agreement.min() > .40, (name, 'normal', agreement.min(), f[agreement.argmin()//3])
    du, dv = (v[t[:, i], 10:12]-v[t[:, 0], 10:12] for i in (1, 2))
    assert np.abs(du[:, 0]*dv[:, 1]-du[:, 1]*dv[:, 0]).min() > 1e-9, 'collapsed UV0'
    assert (v[:, 12:] >= 0).all() and (v[:, 12:] <= 1).all()
    assert (v[:, 13] < .78).all() and (v[:, 17] > .11).all()
    lo, hi = v[:, :3].min(0), v[:, :3].max(0)
    print(name, len(v), len(t), lo, hi, 'min dot', agreement.min(), 'min mm2', size.min()*5e5)
    assert (lo >= [-.18, -.050, 0]).all() and (hi <= [.18, .050, .44]).all()
    if name == 'SM_GatherLens':
        assert (hi-lo > [.038, .022, .19]).all() and (v[:, 12] == 0).all()
        hot = (v[:, 15] > .70) & (v[:, 4] > .5)
        assert hot.any() and np.ptp(v[hot, 2]) > .14 and np.all(v[hot, 14] >= v[hot, 15])
        assert np.all(v[hot, 16] > .50) and np.all(v[hot, 16] <= v[hot, 15])
    else:
        assert (hi-lo > [.28, .075, .38]).all() and lo[2] == 0
        mirror = (v[:, 12] > .8) & (v[:, 17] < .35) & (v[:, 4] > .6)
        assert mirror.sum() > 150 and np.ptp(v[mirror, 2]) > .20
        assert np.ptp(v[mirror, 3]) > .52 and np.ptp(v[mirror, 5]) > .52
    return f


def crosses(a, b):
    """Does an edge of a pass through b? Require actual bedding, not touching AABBs."""
    u, v = b[:, 1]-b[:, 0], b[:, 2]-b[:, 0]
    normal = np.cross(u, v)
    dist = dot(a-b[:, :1], normal[:, None])
    i, j = np.nonzero(dist*np.roll(dist, -1, 1) < 0)
    k = (j+1) % 3
    w = dist[i, j]/(dist[i, j]-dist[i, k])
    p = a[i, j]+w[:, None]*(a[i, k]-a[i, j])-b[i, 0]
    s = dot(np.cross(p, v[i]), normal[i])
    t = dot(np.cross(u[i], p), normal[i])
    return ((s >= 0) & (t >= 0) & (s+t <= dot(normal[i], normal[i]))).any()


def assembly(f, split):
    # Weld exact exported positions across UV/normal splits; every shell must
    # be oriented, closed and linked by physical intersections to the foot.
    p, ix = np.unique(f.reshape(-1, 3), axis=0, return_inverse=True)
    t = ix.reshape(-1, 3)
    a, b = t.ravel(), np.roll(t, -1, 1).ravel()
    key = a*len(p)+b
    assert len(np.unique(key)) == len(key) and np.array_equal(np.sort(key), np.sort(b*len(p)+a))
    count, labels = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(p),)*2), directed=False)
    ids = labels[t[:, 0]]
    assert np.unique(ids[split:]).size == 1 and not (ids[:split] == ids[-1]).any()
    vol = np.bincount(ids, weights=dot(f[:, 0], area(f))/6)
    assert vol.min() > 0, ('reversed shell', vol.min())
    low, high = f.min(1), f.max(1)
    members = [np.flatnonzero(ids == i) for i in range(count)]
    lo = np.array([low[k].min(0) for k in members])
    hi = np.array([high[k].max(0) for k in members])
    reached = {int(lo[:, 2].argmin())}
    todo = list(reached)
    while todo:
        i = todo.pop()
        for j in np.flatnonzero(((lo < hi[i]) & (hi > lo[i])).all(1)):
            if j in reached:
                continue
            x, y = members[i], members[j]
            x = x[((low[x] <= hi[j]) & (high[x] >= lo[j])).all(1)]
            y = y[((low[y] <= hi[i]) & (high[y] >= lo[i])).all(1)]
            for k in range(0, len(x), 64):
                r = x[k:k+64]
                m, n = np.nonzero(((low[r, None] <= high[y]) & (high[r, None] >= low[y])).all(2))
                if len(m) and (crosses(f[r[m]], f[y[n]]) or crosses(f[y[n]], f[r[m]])):
                    reached.add(j)
                    todo.append(j)
                    break
    missing = list(set(range(count))-reached)
    assert not missing, ('floating members', lo[missing], hi[missing])
    print('closed shells on one bearing', count)


def seat(f, stone):
    # A conservative clear box surrounds even the widest part of the shade.
    # The four upward bed triangles must tile a rectangle around every toe.
    near = stone[((stone.min(1) < [.18, .05, .44]) & (stone.max(1) > [-.18, -.05, -1e-6])).all(1)]
    assert len(near) and np.abs(near[:, :, 2]).max() < 1e-6 and (area(near)[:, 2] > 0).all()
    feet = f[(f[:, :, 2] == 0).all(1)]
    bearing = -area(feet)[:, 2]
    assert (bearing > 0).all() and bearing.sum()/2 > .008
    assert (feet.min((0, 1))[:2] < [-.07, -.032]).all() and (feet.max((0, 1))[:2] > [.07, .032]).all()
    # Fan with a common interior vertex and all four corners, no missing side.
    pts, counts = np.unique(near[:, :, :2].reshape(-1, 2), axis=0, return_counts=True)
    assert sorted(counts) == [2, 2, 2, 2, 4]
    lo, hi = pts.min(0), pts.max(0)
    assert (lo < [-.18, -.05]).all() and (hi > [.18, .05]).all()
    corners = pts[counts == 2]
    assert ((corners == lo) | (corners == hi)).all() and np.isclose(area(near)[:, 2].sum()/2, np.prod(hi-lo))
    print('sill', lo, hi, 'flush cm2', bearing.sum()*5000, 'z', near[0, 0, 2])


def depth(f, eye, basis, s, t):
    """First two-sided hit at each sample. Cull in homogeneous coordinates
    before dividing, so a near corner behind the eye can still cast a mask.
    """
    p = (f-eye) @ basis
    x, y, z = p.transpose(2, 0, 1)
    keep = ((x >= s[0]*z).any(1) & (x <= s[-1]*z).any(1) & (y >= t[0]*z).any(1)
            & (y <= t[-1]*z).any(1) & (z > 0).any(1))
    d = np.full((len(t), len(s)), np.inf)
    for tri in p[keep]:
        i, j, k, l = 0, len(s), 0, len(t)
        if tri[:, 2].min() > 0:
            uv = tri[:, :2]/tri[:, 2:]
            i, j = np.searchsorted(s, [uv[:, 0].min(), uv[:, 0].max()+1e-12])
            k, l = np.searchsorted(t, [uv[:, 1].min(), uv[:, 1].max()+1e-12])
            if i == j or k == l:
                continue
        # Ray in camera coordinates is (u,v,1). Its coefficients in the
        # triangle's vertex basis sum to inverse depth; require all positive.
        if abs(np.linalg.det(tri)) < 1e-16:
            continue
        inv = np.linalg.inv(tri)
        w = s[None, i:j, None]*inv[0]+t[k:l, None, None]*inv[1]+inv[2]
        inside = (w >= -1e-10).all(2)
        q = d[k:l, i:j]
        q[inside] = np.minimum(q[inside], 1/w[inside].sum(1))
    return d


def approach(metal, lens, stone, eye):
    aim = EXIT-eye
    aim /= np.linalg.norm(aim)
    right = np.cross([0, 0, 1], aim)
    right /= np.linalg.norm(right)
    basis = np.column_stack((right, np.cross(aim, right), aim))
    q = (lens.reshape(-1, 3)-eye) @ basis
    uv = q[:, :2]/q[:, 2:]
    s, t = (np.linspace(a, b, n) for a, b, n in zip(uv.min(0), uv.max(0), (65, 145)))
    glass = depth(lens, eye, basis, s, t)
    body = depth(metal, eye, basis, s, t)
    wall = depth(stone, eye, basis, s, t)
    bare = np.isfinite(glass)
    clear = (glass < body) & (glass < wall)
    fraction = clear.sum()/bare.sum()
    # Equivalent area on a plane one metre in front of the eye.
    mm2 = clear.sum()*(s[1]-s[0])*(t[1]-t[0])*1e6
    print('local eye', eye, 'aim', aim, 'bare/body/stone/clear', bare.sum(), (glass < body).sum(),
          (glass < wall).sum(), clear.sum(), 'fraction', round(fraction, 4), 'mm2 at 1m', round(mm2, 1))
    assert fraction > .58 and mm2 > 440 and np.ptp(np.where(clear)[0]) > 104


def check(art):
    entries = json.loads((art/'manifest.json').read_text())['meshes']
    for name, mat in [('SM_GatherLight', 'M_SurveyMetal'), ('SM_GatherLens', 'M_GatherLens'),
                      ('SM_GlassTurn', 'M_Spillway')]:
        assert (art/(name+'.bin')).is_file(), ('missing lamp or stair', name)
        assert [x for x in entries if x['name'] == name] == [dict(name=name, file=name+'.bin', mat=mat,
                                                                    nanite=False, collision=False)]
    metal, lens = (streams(art, name) for name in ('SM_GatherLight', 'SM_GatherLens'))
    f = np.concatenate((metal, lens))
    assert 7000 <= len(f) <= 18000
    assembly(f, len(metal))
    back = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])
    gap = depth(lens, EXIT, back, np.array([0.]), np.array([0.]))[0, 0]
    assert .001 < gap < .010 and depth(metal, EXIT, back, np.array([0.]), np.array([0.]))[0, 0] > gap
    print('front exit', EXIT, 'normal +Y gap', gap)
    v, t = load(art/'SM_GlassTurn.bin')
    for origin, quarter, eyes in SEATS:
        rot = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]]) if quarter else np.eye(3)
        stone = (v[t, :3]-origin) @ rot
        seat(f, stone)
        for blocker in (f, stone):
            assert depth(blocker, EXIT, -back, np.linspace(-.4, .4, 7), np.linspace(-.4, .4, 7)).min() > .40
        for eye in eyes:
            approach(metal, lens, stone, (np.array(eye)-origin) @ rot)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
