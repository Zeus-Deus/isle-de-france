"""Offline delivery check: TRACE ART WORKER_ART. The trace comes from check_neri_task.cc."""
import sys
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from numba import njit


def mesh(path):
    with path.open('rb') as f:
        magic, n, m, flags = np.fromfile(f, '<u4', 4)
        assert magic == 0x314d5349 and n and m and not flags
        v = np.fromfile(f, '<f4', int(n)*18).reshape(-1, 18)
        t = np.fromfile(f, '<u4', int(m)*3).reshape(-1, 3)
        assert not f.read(1) and t.max() < n and np.isfinite(v).all()
    return v, t


def load_art(root):
    assert (root/'manifest.json').exists(), 'no delivered art'
    manifest = json.loads((root/'manifest.json').read_text())
    lookup = {item['name']: item for item in manifest['meshes']}
    result = []
    for key in ('SM_FilterSling', 'SM_ClayDisc', 'SM_SlingDock'):
        item = lookup[key]
        assert not item['collision'] and not item['nanite'] and item['mat'] in ('M_Spillway', 'M_SurveyMetal')
        v, t = mesh(root/item['file'])
        assert 0 < len(t) < 30000 and np.allclose(np.linalg.norm(v[:, 3:6], axis=1), 1, atol=.001)
        print(key, len(t), v[:, :3].min(0), v[:, :3].max(0))
        result.append((v, t))
    sling, disc, dock = (v[:, :3] for v, t in result)
    assert abs(sling[:, 2].min()) < .00001 and abs(disc[:, 2].min()) < .00001
    assert abs(disc[:, 2].max()-.046) < .00001 and dock[:, 1].min() > -3.85
    for y in (-3.12, 5.98):
        bed = dock[(abs(dock[:, 1]-y) < .17) & (dock[:, 0] > 106.42)]
        assert len(bed) and abs(bed[:, 2].max()-1.326) < .00001
    return result


def worker(path):
    with path.open('rb') as f:
        magic, n, m, b = np.fromfile(f, '<u4', 4)
        assert magic == 0x314b5257 and b == 61
        bones = np.fromfile(f, 'S32,<i4,3<f4', int(b))
        skin = np.fromfile(f, '3<f4,9<f4,<u4,4u1,4u1', int(n))
        t = np.fromfile(f, '<u4', int(m)*3).reshape(-1, 3)
        assert not f.read(1) and t.max() < n and np.all(skin['f4'].sum(1) == 255)
    return (bones['f2'].astype(float), bones['f1'].copy(), skin['f0'].astype(float),
            skin['f3'].copy(), skin['f4']/255., t)


def matrices(row, piv, parent):
    a = row[13:196].reshape(61, 3).copy()
    a[0, 2] += row[9]
    r = Rotation.from_rotvec(a, degrees=True).as_matrix()
    u = np.zeros_like(piv)
    u[0] = row[10:13]
    for i in range(1, len(r)):
        k = parent[i]
        r[i] = r[k] @ r[i]
        u[i] = u[k]+(r[k]-r[i]) @ piv[i]
    return r, u


@njit
def deform(p, joint, weight, r, u):
    x = np.empty_like(p)
    for i in range(len(p)):
        for k in range(3):
            s = 0.
            for j in range(4):
                if weight[i, j] == 0:
                    continue
                b = joint[i, j]
                s += weight[i, j]*(r[b, k, 0]*p[i, 0] + r[b, k, 1]*p[i, 1]
                                    + r[b, k, 2]*p[i, 2] + u[b, k])
            x[i, k] = s
    return x


# Refit a small BVH to the packed skin. Test proper triangle crossings,
# not a penetration estimate from the nearest vertex. Coplanar seating,
# isolated tangencies and exact edge contacts are not proper crossings.
@njit
def refit(p, t, nodes, box):
    for i in range(len(nodes)-1, -1, -1):
        a, b, child = nodes[i]
        for k in range(3):
            if child:
                lo = min(box[i+1, k], box[child, k])
                hi = max(box[i+1, k+3], box[child, k+3])
            else:
                lo, hi = 1.e6, -1.e6
                for j in range(a, b):
                    for v in range(3):
                        h = p[t[j, v], k]
                        lo, hi = min(lo, h), max(hi, h)
            box[i, k], box[i, k+3] = lo, hi


@njit
def pierces(a, b, c, d, e):
    dx, dy, dz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    ex, ey, ez = d[0]-c[0], d[1]-c[1], d[2]-c[2]
    fx, fy, fz = e[0]-c[0], e[1]-c[1], e[2]-c[2]
    px, py, pz = dy*fz-dz*fy, dz*fx-dx*fz, dx*fy-dy*fx
    det = ex*px+ey*py+ez*pz
    if abs(det) < 1.e-16:
        return False
    x, y, z = a[0]-c[0], a[1]-c[1], a[2]-c[2]
    u = (x*px+y*py+z*pz)/det
    if u <= 0 or u >= 1:
        return False
    qx, qy, qz = y*ez-z*ey, z*ex-x*ez, x*ey-y*ex
    v = (dx*qx+dy*qy+dz*qz)/det
    if v <= 0 or u+v >= 1:
        return False
    t = (fx*qx+fy*qy+fz*qz)/det
    return 1.e-7 < t < 1-1.e-7


@njit
def intersects(p, a, q, b):
    for k in range(3):
        x, y, z = p[a[0], k], p[a[1], k], p[a[2], k]
        u, v, w = q[b[0], k], q[b[1], k], q[b[2], k]
        if max(x, y, z) <= min(u, v, w)+1.e-7 or max(u, v, w) <= min(x, y, z)+1.e-7:
            return False
    for k in range(3):
        if (pierces(p[a[k]], p[a[(k+1)%3]], q[b[0]], q[b[1]], q[b[2]]) or
                pierces(q[b[k]], q[b[(k+1)%3]], p[a[0]], p[a[1]], p[a[2]])):
            return True
    return False


@njit
def crossings(p, t, nodes, box, q, f, other, bounds):
    stack = np.zeros((128, 2), np.int64)
    top, hits, first, second = 1, 0, -1, -1
    while top:
        top -= 1
        i, j = stack[top]
        overlap = True
        for k in range(3):
            if box[i, k+3] <= bounds[j, k]+1.e-7 or bounds[j, k+3] <= box[i, k]+1.e-7:
                overlap = False
                break
        if not overlap:
            continue
        l, h, m = nodes[i]
        a, b, c = other[j]
        if not m and not c:
            for u in range(l, h):
                for v in range(a, b):
                    if intersects(p, t[u], q, f[v]):
                        hits += 1
                        first, second = u, v
        else:
            if m and (not c or h-l >= b-a):
                stack[top, 0], stack[top, 1] = i+1, j
                stack[top+1, 0], stack[top+1, 1] = m, j
            else:
                stack[top, 0], stack[top, 1] = i, j+1
                stack[top+1, 0], stack[top+1, 1] = i, c
            top += 2
    return hits, first, second


class Tree:
    def __init__(self, p, t):
        nodes = []
        centers = p[t].mean(1)
        order = np.arange(len(t))

        def divide(a, b):
            i = len(nodes)
            nodes.append([a, b, 0])
            if b-a > 8:
                mid = (a+b)//2
                x = centers[order[a:b]]
                order[a:b] = order[a:b][np.argpartition(x[:, np.ptp(x, axis=0).argmax()], mid-a)]
                divide(a, mid)
                nodes[i][2] = len(nodes)
                divide(mid, b)
        divide(0, len(t))
        self.t, self.nodes = t[order].astype(np.int32), np.array(nodes)
        self.box = np.empty((len(nodes), 6))
        self.move(p)

    def move(self, p):
        self.p = np.ascontiguousarray(p, float)
        refit(self.p, self.t, self.nodes, self.box)
        return self

    def against(self, other):
        return crossings(self.p, self.t, self.nodes, self.box,
                         other.p, other.t, other.nodes, other.box)


def validate(rows, art, root):
    assert rows.shape[1] == 217 and np.isfinite(rows).all()
    piv, parent, p, j, w, t = worker(root/'SK_Neri.bin')
    body = Tree(p, t)
    # Dominant-bone regions, triangles wholly inside each mask. Ignore
    # adjacent seams, but not a loose finger crossing the belt or pouch.
    main = j[:, 0]
    hands = (main >= 21) & (main <= 52)
    forearms = hands | np.isin(main, [19, 20])
    clothes = np.isin(main, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    masks = [('arm:clothes', forearms, clothes), ('hand:sleeve', hands, np.isin(main, [14, 15])),
             ('hands', hands & (main%2 == 1), hands & (main%2 == 0)),
             ('tips:palm', np.isin(main, [27, 28, 33, 34, 39, 40, 45, 46, 51, 52]), np.isin(main, [21, 22]))]
    for i in (23, 29, 35, 41):
        masks.append(('digits'+str(i), (main >= i) & (main < i+6), hands & (main >= i+6)))
    regions = [(key, Tree(p, t[a[t].all(1)]), Tree(p, t[b[t].all(1)])) for key, a, b in masks]
    sling, disc, dock = (Tree(v[:, :3], f) for v, f in art)
    base, ceramic = (obj.p.copy() for obj in (sling, disc))
    neighbors = []
    for name in ('Clockwork', 'Reed', 'Headworks', 'MeasureStreet'):
        v, faces = mesh(root/('SM_'+name+'.bin'))
        x = v[faces, :3]
        mask = ((x.min(1) < [108., 7., 2.45]) & (x.max(1) > [105.8, -3.9, .34])).all(1)
        neighbors.append((name, Tree(v[:, :3], faces[mask])))
    for name, obj in neighbors:
        assert not dock.against(obj)[0], name
    # Invariant internal contacts: no crossings and overlapping flat annuli.
    second = Tree(ceramic+[0, 0, .068], disc.t)
    disc.move(ceramic+[0, 0, .022])
    assert not disc.against(sling)[0] and not disc.against(second)[0]
    def span(x, z):
        r = np.linalg.norm(x[abs(x[:, 2]-z)<1.e-6, :2], axis=1)
        return r.min(), r.max()
    for a, b, z in ((base, disc.p, .022), (disc.p, second.p, .068)):
        lo, hi = span(a, z)
        l, h = span(b, z)
        assert min(hi, h)-max(lo, l) > .005
    # Contact gauge: vertices on the straight part of the 32-sided wrap.
    # Radius is its circumradius (faceting adds <=0.09 mm clearance).
    pin = Rotation.from_euler('y', 14, degrees=True).as_matrix()
    groups = []
    for i in (0, 1):
        # Check the measured sleeve and top stop on the exported mesh.
        local = (base-[0, (i*2-1)*.186, .094]) @ pin + [0, 0, .094]
        radius = np.linalg.norm(local[:, :2], axis=1)
        straight = (abs(radius-.01728) < 1.e-6) & (local[:, 2] > .034)
        assert straight.sum() >= 264 and (abs(local[straight, 2]-.128) < 1.e-6).any()
        stop = radius[abs(local[:, 2]-.1301) < 1.e-6]
        assert stop.min() < .01801 and stop.max() >= .02349
        groups.append([np.where(np.isin(j[:, 0], np.arange(a+i, b+i, 2)))[0]
                       for a, b in ((21, 23), (47, 53), (23, 29), (29, 35), (41, 47), (35, 41))])
    errors = {}
    def check(label, a, b):
        n, u, v = a.against(b)
        if n:
            rec = errors.setdefault(label, [0, 0, None])
            rec[0] += 1
            if rec[1] < n:
                rec[1:] = [n, [row[:5].round(5).tolist(), a.t[u].tolist(), b.t[v].tolist(),
                               a.p[a.t[u]].mean(0).round(5).tolist()]]
    for count in (1, 2):
        frames = rows[rows[:, 0] == count]
        assert set(frames[:, 2]) == set(range(7))
        assert np.all(np.diff(frames[:, 1]) > 0) and np.all(np.diff(frames[:, 2]) >= 0)
        for phase in (1, 2, 3, 4, 6):
            seq = frames[frames[:, 2] == phase]
            walking = phase in (3, 6)
            assert np.diff(seq[:, 1]).max() <= (.02501 if walking else .00834)
            assert seq[0, 4] < .025 and seq[-1, 4] > .975
            if walking:
                ends = [-3.12, 5.98] if phase == 3 else [5.98, -3.12]
                assert np.allclose(seq[[0, -1], 11], ends, atol=.002)
                assert np.ptp(seq[:, 9]) > 89 and set(seq[:, 8]) == {1, 2, 3}
            else:
                assert (seq[:, 8] == 3).all()
        held, slips, gauges, events = [], [], [], {}
        arcs, caps, clearance = [], [], []
        for row in frames:
            _, time, job, age, progress, stock, manifest, load, planted = row[:9]
            r, u = matrices(row, piv, parent)
            x = deform(p, j, w, r, u)
            body.move(x)
            check('worker:dock', body, dock)
            for key, a, b in regions:
                check(key, a.move(x), b.move(x))
            for name, obj in neighbors:
                check('worker:'+name, body, obj)
            props = row[196:].reshape(3, 7)
            assert int(props[:, 0].sum()) == (count+1 if 1 <= job <= 4 else 0)
            if not props[0, 0]:
                continue
            assert manifest == count and (stock >= count if job == 1 else load == count)
            origin, turn = props[0, 1:4], Rotation.from_rotvec(props[0, 4:], degrees=True).as_matrix()
            sling.move(base @ turn.T + origin)
            for k in range(count+1):
                obj = sling if not k else disc.move(ceramic @ turn.T + props[k, 1:4])
                if k:
                    h = .022+.046*(k-1)
                    assert np.linalg.norm(origin+h*turn[:, 2]-props[k, 1:4]) < 2.e-7
                    assert np.array_equal(props[k, 4:], props[0, 4:])
                check('worker:freight', body, obj)
                check('freight:dock', obj, dock)
                for name, other in neighbors:
                    check('freight:'+name, obj, other)
            seated = abs(origin[2]-1.326) < 1.e-6
            if seated:
                assert 106.1649 <= origin[0] <= 106.5151 and planted == 3
                assert abs(origin[1]-(-3.12 if job < 3 else 5.98)) < .00001
            if (job == 1 and progress < .024) or (job == 4 and progress > .976):
                assert sling.box[0, 3] < 106.31 and seated
                events.setdefault('covered in' if job == 1 else 'covered out', time)
            gripping = (job == 1 and progress >= .935) or job in (2, 3) or (job == 4 and progress < .42)
            assert seated or gripping
            if not seated:
                events.setdefault('raised', time)
            elif job == 4:
                events.setdefault('set', time)
            if job == 4 and .604 < progress < .63:
                for side, indices in enumerate(groups):
                    pts = ((x[np.concatenate(indices)]-origin) @ turn - [0, (2*side-1)*.186, .094]) @ pin
                    clearance.append(np.linalg.norm(pts[:, :2], axis=1).min()-.024)
            if gripping:
                events.setdefault('closed', time)
                events['last grip'] = time
                held.append(time)
                for side, indices in enumerate(groups):
                    sign = 2*side-1
                    wrist = (r[21+side] @ piv[21+side]+u[21+side]-origin) @ turn
                    slips.append(np.linalg.norm(wrist-[-.07762366, sign*.222, .11335375]))
                    distances, angles = [], []
                    for group, ids in enumerate(indices):
                        pts = (x[ids]-origin) @ turn - [0, sign*.186, .094]
                        pts = pts @ pin + [0, 0, .094]
                        if group == 1:
                            radius = np.linalg.norm(pts[:, :2], axis=1)
                            caps.append(.1301-pts[(radius > .018) & (radius < .0233), 2].max())
                        band = pts[(pts[:, 2] >= .035) & (pts[:, 2] <= .128)]
                        radius = np.linalg.norm(band[:, :2], axis=1)
                        a, b = band[radius.argmin(), :2]
                        angles.append(np.degrees(np.arctan2(b, a)))
                        distances.append(radius.min()-.01728)
                    angles.sort()
                    arcs.append(360-np.diff(angles+[angles[0]+360]).max())
                    gauges.append(distances)
        print(count, len(frames), 'samples;', len(held), 'grips;', {k:float(v) for k,v in events.items()}, flush=True)
        g = np.array(gauges)*1000
        print('max wrist slip mm', max(slips)*1000, 'palm thumb index middle ring pinky mm',
              g.min(0).round(3), g.max(0).round(3), flush=True)
        print('proper crossings', errors, flush=True)
        assert events['covered in'] < events['closed'] < events['raised'] < events['set'] < events['last grip'] < events['covered out']
        print('min arc deg, max thumb-stop gap mm, min released clearance mm',
              min(arcs), max(caps)*1000, min(clearance)*1000)
        assert min(arcs) > 180 and min(caps) >= 0 and max(caps) < .001
        assert min(clearance) > .003
        assert max(slips) < .00025 and g.min() >= 0 and g.max() < 1.6
    assert not errors, errors


if __name__ == '__main__':
    validate(np.loadtxt(sys.argv[1]), load_art(Path(sys.argv[2])), Path(sys.argv[3]))
