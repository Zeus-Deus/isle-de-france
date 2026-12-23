"""Triangle checks on assembled, hard-edged kitchen parts (authoring basis)."""
import numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def dot(a, b):
    return (a*b).sum(-1)


def parts(v, t):
    # Weld split normals and UV seams for topology, not for rendering.
    assert np.isfinite(v).all() and (abs(v[:, 9]) == 1).all()
    n, s = v[:, 3:6], v[:, 6:9]
    assert max(abs(dot(n, n)-1).max(), abs(dot(s, s)-1).max(), abs(dot(n, s)).max()) < .001
    assert v[:, 12:].min() >= 0 and v[:, 12:].max() <= 1
    p = v[:, :3].astype(float)
    f = p[t]
    a, b, c = f.transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    area = np.linalg.norm(cross, axis=1)
    assert area.min() > 1.e-10, area.min()
    cos = dot(n[t].mean(1), cross)/area
    assert cos.min() > 0, ('backward shading', cos.min(), f[cos.argmin()])
    a_uv, b_uv, c_uv = v[t, 10:12].transpose(1, 0, 2).astype(float)
    u, w = b_uv-a_uv, c_uv-a_uv
    assert (abs(u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0]) > 1.e-12).all(), 'singular UV'
    points, index = np.unique(p, axis=0, return_inverse=True)
    tri = index.reshape(-1)[t]
    i, j = tri.ravel(), np.roll(tri, -1, axis=1).ravel()
    edge = i*len(points)+j
    assert np.array_equal(np.sort(edge), np.sort(j*len(points)+i)), 'open or reversed edge'
    assert np.unique(edge).size == edge.size, 'non-manifold edge'
    graph = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(points),)*2)
    count, group = connected_components(graph, directed=False)
    label = group[tri[:, 0]]
    start = points[np.unique(group, return_index=True)[1]]
    volume = np.bincount(label, dot(a-start[label], cross))/6
    assert volume.min() > 0, ('inside out', start[volume.argmin()])
    print(len(f), 'triangles,', count, 'closed parts; least normal agreement', round(cos.min(), 3))
    return np.split(f[np.argsort(label)], np.cumsum(np.bincount(label))[:-1])


@njit
def separated(a, b, axis, eps):
    aa = a @ axis
    bb = b @ axis
    return max(aa.min()-bb.max(), bb.min()-aa.max()) > eps*np.sqrt(axis @ axis)


@njit
def touches(a, b, eps):
    # Triangle SAT, including coplanar edge normals for flat bearing faces.
    u = np.empty((3, 3))
    w = np.empty((3, 3))
    for i in range(3):
        u[i] = a[i] - a[i-1]
        w[i] = b[i] - b[i-1]
    n, m = np.cross(u[0], u[1]), np.cross(w[0], w[1])
    if separated(a, b, n, eps) or separated(a, b, m, eps):
        return False
    for i in range(3):
        if separated(a, b, np.cross(n, u[i]), eps) or separated(a, b, np.cross(m, w[i]), eps):
            return False
        for j in range(3):
            if separated(a, b, np.cross(u[i], w[j]), eps):
                return False
    return True


@njit
def linked(a, lo, hi, b, lower, upper, eps):
    for i in range(len(a)):
        for j in range(len(b)):
            if (hi[i, 0]+eps < lower[j, 0] or upper[j, 0]+eps < lo[i, 0] or
                    hi[i, 1]+eps < lower[j, 1] or upper[j, 1]+eps < lo[i, 1] or
                    hi[i, 2]+eps < lower[j, 2] or upper[j, 2]+eps < lo[i, 2]):
                continue
            if touches(a[i], b[j], eps):
                return True
    return False


def support(groups, ground=None):
    # Follow real face contacts all the way out to each piece of food.
    eps = .000012
    solids = groups if ground is None else [ground] + groups
    bounds = [(np.ascontiguousarray(f), f.min(1), f.max(1)) for f in solids]
    lo = np.array([b.min(0) for _, b, _ in bounds])
    hi = np.array([b.max(0) for _, _, b in bounds])
    reached = np.zeros(len(bounds), bool)
    reached[0] = True
    queue = [0]
    while queue:
        i = queue.pop()
        for j in np.flatnonzero(~reached & (lo <= hi[i]+eps).all(1) & (hi >= lo[i]-eps).all(1)):
            if linked(*bounds[i], *bounds[j], eps):
                reached[j] = True
                queue.append(j)
    assert reached.all(), ('loose pieces', len(lo[~reached]), lo[~reached][:15], hi[~reached][:15])


def within(f, lo, hi):
    return f[(f.min(1) < hi).all(1) & (f.max(1) > lo).all(1)]


def distances(f, eye, target):
    a, b, c = f.transpose(1, 0, 2)
    x, y = b-a, c-a
    h = np.cross(target-eye, y)
    det = dot(x, h)
    good = abs(det) > 1.e-14
    den = np.where(good, det, 1)
    v = eye-a
    u = np.cross(v, x)
    s, t = dot(v, h)/den, dot(target-eye, u)/den
    return (dot(y, u)/den)[good & (s >= -1.e-7) & (t >= -1.e-7) & (s+t <= 1.0000001)]


def sees(f, eye, p):
    eye = np.asarray(eye)
    local = within(f, np.minimum(eye, p)-1.e-5, np.maximum(eye, p)+1.e-5)
    d = distances(local, eye, p)
    return not ((d > 0) & (d < .99998)).any()


def bearing(f, x, y, z, up=True):
    d = distances(f, np.array([x, y, z]), np.array([x, y, z+1]))
    return abs((max if up else min)(d)) < .00001


def seats(fixed, ground, old, center, sling, disc, upper):
    local = fixed-center
    # Reject even AABB overlaps with the reserved hand and lift envelope.
    f = np.concatenate((fixed, old))
    forbidden = within(f, center+[-.48, -.36, .00001], center+[.24, .36, .56])
    assert not len(forbidden), ('blocked lift', forbidden[:2])
    cargo = np.concatenate((sling, disc+[0, 0, .022]))
    # Keep any contact with old art at the fixings in the floor or counter.
    a, b = fixed.min((0, 1)), fixed.max((0, 1))
    a[2] = 1.0581 if upper else -3.519
    intrusion = within(old, a, b)
    assert not len(intrusion), ('check contact with existing architecture', intrusion[:2])
    retreat = within(f, center+[-.61, -.36, .14], center+[.24, .36, .56])
    assert not len(retreat), 'cannot retract loaded sling'
    for sign in (-1, 1):
        post = sling.reshape(-1, 3)
        grip = post[(abs(post[:, 1]-sign*.186) < .020) & (post[:, 2] > .055) & (post[:, 2] < .125)]
        assert len(grip) and np.ptp(grip, axis=0)[2] > .055
        assert np.ptp(grip, axis=0)[1] > .032
    assert (cargo.min((0, 1)) >= [-.122, -.211, -.000001]).all()
    assert (cargo.max((0, 1)) <= [.122, .211, .146]).all()
    assert bearing(sling, .092, 0., .022) and bearing(disc, .092, 0., 0., False)
    for sign in (-1, 1):
        for x in np.linspace(-.052, .052, 9):
            for y in sign*np.array([.064, .074, .084]):
                assert bearing(local, x, y, 0) and bearing(sling, x, y, 0, False), (x, y)
    # Sample the attachment to the actual high course / paving, not its datum.
    feet = local[local[:, :, 2].max(1) < (-.28 if upper else -1.02)]
    points = feet.mean(1)
    assert len(points)
    contacts = []
    for p in points:
        z = distances(ground, p+center, p+center+[0, 0, 1])
        if len(z) and -.00001 <= z.max() <= .012:
            contacts.append(p)
    assert len(contacts) and np.ptp(contacts, axis=0)[1] > (.28 if upper else 1.2)
    if not upper:
        contact = np.array(contacts)
        assert (np.linalg.norm(contact[:, :2], axis=1) < .16).any(), 'missing middle support'
        # Empty socket must actually breathe between the runners.
        for y in [-.027, .0, .027]:
            d = distances(local, np.array([.012, y, .05]), np.array([.012, y, -.12]))
            assert not ((d >= 0) & (d <= 1)).any(), 'blind mouth'
    spot = np.array([-.107, .190, -.007])
    assert bearing(local, *spot)
    scene = np.concatenate((f, cargo+center))
    for offset in ([-.47, 0, .6], [-.96, .31, .6]):
        assert sees(scene, center+offset, center+spot), ('hidden seat', offset)
    print('contacts', len(contacts), 'spread', np.ptp(contacts, axis=0).round(4), 'seat', center+spot)


def radii(f):
    # Exact closest approach to the shaft over the projected triangle.
    a = f[:, :, 1:]
    b = np.roll(a, -1, 1)
    d = b-a
    t = np.clip(-dot(a, d)/np.maximum(dot(d, d), 1.e-24), 0, 1)
    r = np.linalg.norm(a+t[:, :, None]*d, axis=2).min(1)
    h = a[:, :, 0]*b[:, :, 1]-b[:, :, 0]*a[:, :, 1]
    return np.where((h.min(1) > 0) | (h.max(1) < 0), 0., r)


def sweep(turning, fixed):
    # Bound the entire revolution by overlapping axial slabs per triangle.
    # Unlike a handful of sampled rotations, this includes every blade edge.
    inner = radii(fixed)
    outer = np.linalg.norm(turning[:, :, 1:], axis=2).max(1)
    left, right = turning[:, :, 0].min(1), turning[:, :, 0].max(1)
    lo, hi = fixed[:, :, 0].min(1), fixed[:, :, 0].max(1)
    gaps = []
    for i in np.flatnonzero((lo < right.max()+.001) & (hi > left.min()-.001) & (inner < .22)):
        test = (left < hi[i]+.001) & (right > lo[i]-.001)
        if test.any():
            gaps.append((inner[i]-outer[test].max(), i))
    gap, face = min(gaps)
    assert gap > .0008, ('sweep obstructed', gap, fixed[face])
    assert .19 < outer.max() < .206 and left.min() < -.06 and right.max() > .164
    assert ((inner > .012) & (inner < .017) & (lo > .05) & (hi < .12)).any(), 'missing journal'
    for x in (-.077, .086):
        bearing = inner[(lo <= x) & (hi >= x)]
        assert .013 < bearing.min() < .0145
        shaft = outer[(left <= x) & (right >= x)]
        assert len(shaft) and .010 < shaft.max() < .011
    disks = (lo <= .001) & (hi >= -.001)
    assert .21 < inner[disks].min() < .22
    print('continuous radial bound (mm)', round(1000*gap, 3))
