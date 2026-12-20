"""Judge check_sand_watch --samples against the indexed refuge and strand."""
from pathlib import Path
import re
import struct
import sys

import numpy as np


SOURCE = Path(__file__).resolve().parents[2] / 'Source/Morne'


def strand():
    # Rebuild both halves of each sheared quad, including the home triangle.
    raw = (SOURCE / 'SandFooting.h').read_text()
    field = np.array([[int(v) for v in s.split(',')]
                      for s in re.findall(r'\{([0-9,]+)\},', raw)]) * 1.e-6
    assert field.shape == (47, 31)
    x = -5.05 + .038 * np.arange(47)[:, None]
    y = field[:, :1] + .0358490566 * np.arange(30)
    v = np.stack((np.broadcast_to(x, y.shape), y, field[:, 1:]), axis=2)
    a, b, c, d = v[:-1, :-1], v[1:, :-1], v[1:, 1:], v[:-1, 1:]
    triangles = np.stack((a, b, c, a, c, d), axis=2).reshape(-1, 3, 3)
    a, b, c = triangles.transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    assert (normals[:, 2] > 0).all()
    assert np.max(np.linalg.norm(normals[:, :2], axis=1) / normals[:, 2]) < .19
    xy = np.array([-4.81, 1.96])
    edges = np.roll(triangles, -1, axis=1) - triangles
    offsets = xy - triangles[:, :, :2]
    inside = (edges[:, :, 0]*offsets[:, :, 1] >= edges[:, :, 1]*offsets[:, :, 0]).all(axis=1)
    i, = np.flatnonzero(inside)
    z = a[i, 2] - normals[i, :2] @ (xy-a[i, :2]) / normals[i, 2]
    return triangles, np.append(xy, z)


def refuge(path):
    with path.open('rb') as f:
        magic, n, m, flags = struct.unpack('<4I', f.read(16))
        assert magic == 0x314d5349 and 0 < n <= 3*m and m == 19084 and flags == 0
        xyz = np.fromfile(f, '<f4', n*18).reshape(n, 18)[:, :3].astype(float)
        idx = np.fromfile(f, '<u4', m*3).reshape(m, 3)
        assert not f.read(1) and np.isfinite(xyz).all() and idx.max() < n
    return xyz[idx]


def hits(triangles, eye, anchor):
    # Batch two-sided Möller-Trumbore on finite segments. Cull only by the
    # bounds of actual triangle groups, independent of the runtime envelopes.
    delta = eye-anchor
    assert (delta[:, 2] > 0.).all()
    slope = delta[:, :2] / delta[:, 2:]
    hit = np.zeros(len(eye), dtype=bool)
    centres = triangles.mean(axis=1)

    def dot(u, v):
        return np.einsum('...i,...i->...', u, v)

    def visit(ids, rays):
        tri = triangles[ids]
        lo, hi = tri.min(axis=(0, 1))-1.e-9, tri.max(axis=(0, 1))+1.e-9
        p = anchor[rays]
        near = np.maximum(0., lo[2]-p[:, 2])
        far = np.minimum(delta[rays, 2], hi[2]-p[:, 2])
        start = p[:, :2] + near[:, None]*slope[rays]
        end = p[:, :2] + far[:, None]*slope[rays]
        rays = rays[(near <= far) & ~hit[rays] & (np.minimum(start, end) <= hi[:2]).all(axis=1)
                    & (np.maximum(start, end) >= lo[:2]).all(axis=1)]
        if not len(rays):
            return
        if len(ids) > 48:
            order = ids[centres[ids, (hi-lo).argmax()].argsort()]
            visit(order[:len(ids)//2], rays)
            visit(order[len(ids)//2:], rays)
            return
        a, b, c = tri.transpose(1, 0, 2)
        d = delta[rays, None]
        q = anchor[rays, None]-a
        h = np.cross(d, c-a)
        k = np.cross(q, b-a)
        det = dot(b-a, h)
        inv = np.divide(1., det, out=np.zeros_like(det), where=det != 0.)
        u, v, t = dot(q, h)*inv, dot(d, k)*inv, dot(c-a, k)*inv
        hit[rays] = ((det != 0.) & (u >= -1.e-10) & (v >= -1.e-10) & (u+v <= 1.+1.e-10)
                     & (t >= -1.e-10) & (t <= 1.+1.e-10)).any(axis=1)

    visit(np.arange(len(triangles)), np.arange(len(eye)))
    return hit


def main(art, trace):
    ground, home = strand()
    wood = refuge(art / 'SM_SandRefuge.bin')
    rows = np.loadtxt(trace, ndmin=2)
    assert rows.shape[1] == 10 and np.isfinite(rows).all()
    view, walk, direction = rows[:, :3].T
    eye, anchor, clear = rows[:, 3:6], rows[:, 6:9], rows[:, 9]
    assert set(clear) <= {0., 1.}
    bark = hits(wood+home, eye, anchor)
    sand = hits(ground, eye, anchor)
    open_ray = ~(bark | sand)
    leak = (clear == 1.) & ~open_ray
    lost = (clear == 0.) & open_ray
    lip = anchor[:, 0] < home[0]+.254
    print('rays', len(eye), 'refuge hits', bark.sum(), 'strand hits', sand.sum(),
          'false clear', leak.sum(), 'conservatively hidden', lost.sum(), '/', open_ray.sum())
    for i in np.flatnonzero(leak)[:3]:
        print('leak', i, eye[i], anchor[i])
    groups = [('standing', view == 0), ('crouched', view == 1), ('bowed', view == 2),
              ('fixed', view == 3), ('approach', walk == 1), ('stationary', walk == 0),
              ('leaving', lip & (direction > 0)), ('returning', lip & (direction < 0))]
    for name, mask in groups:
        available = (mask & open_ray).sum()
        accepted = available - (mask & lost).sum()
        print(name, 'blocked', (mask & ~open_ray).sum(), 'retained', accepted, '/', available)
        assert (mask & bark).sum() > 10 and available > 50 and accepted >= .7*available, name
    assert not leak.any(), 'sight through the refuge or strand'
    assert lost.sum() < .1*open_ray.sum(), 'too few views past the torn lip'


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
