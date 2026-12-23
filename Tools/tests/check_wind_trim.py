"""check_wind_trim.py ART: co-directed coplanar faces in the docked court."""
from pathlib import Path
import sys

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_wind_court import AXIS, DOCK, NAMES, read_art


# Survey metres; allow a micron of plane error. Report even thin, partial
# overlaps. Shared edges and point contacts have no area, unlike a sliver.
PLANE = 1.e-6
MIN_AREA = 1.e-11


@njit
def cross(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


@njit
def overlap(a, b, n):
    # Dominant-axis projection retains >= 1/sqrt(3) of the area. Clip the
    # first triangle by each closed half-plane of the second, preserving
    # crossing points even when neither triangle has an interior vertex.
    axis = np.argmax(np.abs(n))
    u, v = (axis+1) % 3, (axis+2) % 3
    poly = np.empty((8, 2))
    buf = np.empty_like(poly)
    rim = np.empty((3, 2))
    for i in range(3):
        poly[i, 0], poly[i, 1] = a[i, u], a[i, v]
        rim[i, 0], rim[i, 1] = b[i, u], b[i, v]
    size = 3
    for i in range(3):
        start, end = rim[i-1], rim[i]
        count = 0
        for j in range(size):
            p, q = poly[(j-1) % size], poly[j]
            dp, dq = cross(start, end, p)*n[axis], cross(start, end, q)*n[axis]
            if dp*dq < 0:
                t = dp/(dp-dq)
                for k in range(2):
                    buf[count, k] = p[k]+t*(q[k]-p[k])
                count += 1
            if dq >= 0:
                buf[count, 0], buf[count, 1] = q[0], q[1]
                count += 1
        if count < 3:
            return 0.
        poly, buf = buf, poly
        size = count
    twice = sum([cross(poly[0], poly[i-1], poly[i]) for i in range(2, size)])
    return abs(.5*twice/n[axis])


@njit
def in_plane(a, b, n):
    for j in range(3):
        d = 0.
        for k in range(3):
            d += (b[j, k]-a[0, k])*n[k]
        if abs(d) > PLANE:
            return False
    return True


@njit
def sweep(f, normals, lo, hi, order):
    hits = []
    for pos, i in enumerate(order):
        for q in range(pos+1, len(order)):
            j = order[q]
            if lo[j, 1] > hi[i, 1]+PLANE:
                break
            if (lo[j, 0] > hi[i, 0]+PLANE or lo[i, 0] > hi[j, 0]+PLANE or
                    lo[j, 2] > hi[i, 2]+PLANE or lo[i, 2] > hi[j, 2]+PLANE):
                continue
            # Opposed seats are bearing contacts, not two competing skins.
            if normals[i] @ normals[j] < 1.-1.e-7:
                continue
            if in_plane(f[i], f[j], normals[i]) and in_plane(f[j], f[i], normals[j]):
                area = overlap(f[i], f[j], normals[i])
                if area > MIN_AREA:
                    hits.append((i, j, area))
    return hits


def conflicts(f):
    a, b, c = f.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    lo, hi = f.min(1), f.max(1)
    return sweep(f, normals, lo, hi, np.argsort(lo[:, 1]))


def controls():
    a = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    for b in (a[::-1], a+[0, 0, .0001], a+[1, 0, 0], [1, 1, 0]-a,
              [1.01, 1.01, 0]-a, a+np.diag([0., 0., .1])):
        assert not conflicts(np.stack((a, b))), b
    for b, area in ((a, .5), (a+[.99998, 0, 0], 2.e-10),
                    (a*.2+[.3, .3, 0], .02), ([.75, .75, 0]-a, .3125)):
        for sign in (-1, 1):
            f = np.stack((a, b))[:, ::sign].copy()
            f[:, :, 2] = 2*f[:, :, 0]-f[:, :, 1]
            hits = conflicts(f)
            assert len(hits) == 1 and np.isclose(hits[0][2], area*np.sqrt(6), atol=1.e-14), hits
    print('controls: opposed, offset, point, seam, disjoint, tilted; duplicate, sliver, nested, crossing')


def check(root):
    controls()
    groups = read_art(root)
    labels, parts = [], []
    for name, group, offset in zip(NAMES, groups, (0, 0, DOCK, DOCK, AXIS), strict=True):
        for i, part in enumerate(group):
            labels.append(f'{name}:{i}')
            parts.append(part+offset)
    f = np.concatenate(parts)
    owner = np.repeat(np.arange(len(parts)), list(map(len, parts)))
    hits = conflicts(f)
    pairs = {}
    for i, j, area in hits:
        key = tuple(sorted((owner[i], owner[j])))
        pairs[key] = pairs.get(key, 0.)+area
    for (i, j), area in sorted(pairs.items()):
        print(labels[i], labels[j], 'mm2', round(area*1.e6, 6),
              'bounds', np.maximum(parts[i].min((0, 1)), parts[j].min((0, 1))).round(6),
              np.minimum(parts[i].max((0, 1)), parts[j].max((0, 1))).round(6))
    print(len(hits), 'triangle pairs;', len(pairs), 'part pairs;',
          round(sum(pairs.values())*1.e6, 6), 'mm2 summed co-directed overlap')
    assert not hits, 'competing coplanar surfaces'


if __name__ == '__main__':
    check(Path(sys.argv[1]))
