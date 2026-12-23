"""Check the dry switchback in survey metres. Run with a joined ART directory."""
from pathlib import Path
import json
import sys
import numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
from assets import load

art = Path(sys.argv[1])
manifest = json.loads((art/'manifest.json').read_text())['meshes']


def fabric(key):
    name = 'SM_' + key
    entries = [m for m in manifest if m['name'] == name]
    assert entries == [dict(name=name, file=name+'.bin', mat='M_Spillway',
                            nanite=False, collision=False)], name
    v, t = load(art/(name+'.bin'))
    assert np.unique(t).size == len(v) and t.max() < len(v) and np.isfinite(v).all(), key
    a, b, c = v[t, :3].astype(float).transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    assert np.min(np.einsum('ijk,ik->ij', v[t, 3:6], n)) > 0., key
    assert np.max(abs(np.linalg.norm(v[:, 3:6], axis=1)-1)) < .00001, key
    return v[t]


def hits(f, low, high):
    """Box axes, triangle normal and nine edge cross axes."""
    low, high = np.array(low), np.array(high)
    near = (f.min(1) < high).all(1) & (f.max(1) > low).all(1)
    q = f[near].astype(float) - (low+high)*.5
    e = q - np.roll(q, 1, axis=1)
    axes = np.concatenate((np.cross(e[:, 0], e[:, 1])[:, None],
                           np.cross(e[:, :, None], np.eye(3)).reshape(len(e), 9, 3)), axis=1)
    dots = axes @ q.transpose(0, 2, 1)
    limit = abs(axes) @ ((high-low)*.5) + 1.e-10
    return np.flatnonzero(near)[((dots.min(2) <= limit) & (dots.max(2) >= -limit)).all(1)]


old = fabric('Undercroft')
neck = (103.88, -11.42, -3.485), (105.52, -10.24, -1.30)
ranges = [(14796, 14860), (39424, 39592), (39592, 39788), (39956, 40152),
          (40152, 40320), (40516, 40684), (40684, 40880)]
obstructions = hits(old[:, :, :3], *neck)
assert len(obstructions) == 488 and len(old) == 54096, 'wrong fallback room'
assert all(any(a <= i < b for a, b in ranges) for i in obstructions)
shoulders = (104.28, -11.42, -3.485), (105.12, -10.24, -1.44)
assert len(hits(old[:, :, :3], *shoulders)), 'expected the original south wall'
opened = fabric('WashPass')
room = opened[:, :, :3]
assert not len(hits(room, *shoulders)), 'south wall still blocks shoulders'
assert not len(hits(room, np.add(neck[0], .00001), np.subtract(neck[1], .00001))), 'lost reveal'


def closed(f):
    # Weld the UV charts in position only, then pair oppositely wound edges.
    _, ids = np.unique(f.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3).astype(np.int64)
    other = np.roll(ids, 1, axis=1)
    scale = ids.max()+1
    assert np.array_equal(np.sort((ids*scale+other).ravel()), np.sort((other*scale+ids).ravel()))


# Retain every corner, chart, colour and normal of the flags, piers, ribs,
# and intervening stones, in their original order. Check the new caps too.
end = count = 0
cuts = []
for a, b in [(0, 14796), (14860, 39424), (39788, 39956), (40320, 40516), (40880, len(old))]:
    start, = np.flatnonzero((room[end:] == old[a, :, :3]).all((1, 2))) + end
    if start > end:
        cuts.append(room[end:start])
    end = start + b - a
    count += b-a
    assert np.array_equal(old[a:b], opened[start:end]), ('changed adjoining work', a, b)
assert count == len(old)-sum(b-a for a, b in ranges)
fragments = np.concatenate(cuts)
closed(fragments)
assert not len(hits(fragments, (103.80001, -11.12, -3.57999), (105.59999, -10.24, -1.22001)))
for axis, value, sign in ((0, 103.8, 1), (0, 105.6, -1), (2, -3.58, 1), (2, -1.22, -1)):
    cap = fragments[(fragments[:, :, axis] == np.float32(value)).all(1)].astype(float)
    a, b, c = cap.transpose(1, 0, 2)
    area = np.cross(b-a, c-a)[:, axis]*sign*.5
    assert min(area) > 0 and area.sum() > 1., ('incomplete cut end', axis, value, min(area), area.sum())


def cast(f, axis, u, v, low, high, sign):
    """Oriented, bounded ray along one survey axis. Return all hit heights."""
    p = f[:, :, [(axis+1) % 3, (axis+2) % 3, axis]]
    mask = ((p.min(1) <= (u, v, high)) & (p.max(1) >= (u, v, low))).all(1)
    a, b, c = p[mask].astype(float).transpose(1, 0, 2)
    e, d = b-a, c-a
    cross = lambda x, y: x[:, 0]*y[:, 1]-x[:, 1]*y[:, 0]
    size = cross(e, d)
    offset = np.array([u, v])-a[:, :2]
    den = np.where(sign*size > 1.e-11, size, np.inf)
    s, t = cross(offset, d)/den, cross(e, offset)/den
    z = a[:, 2]+s*e[:, 2]+t*d[:, 2]
    return z[(sign*size > 1.e-11) & (s >= -1.e-7) & (t >= -1.e-7) &
             (s+t <= 1.0000001) & (low <= z) & (z <= high)]


lining = room[end:]
assert len(lining), 'bare sawcut: missing sill and jambs'
closed(lining)
for y in (-10.43, -10.61, -10.92, -11.06, -11.10, -11.16):
    for z in (-3.38, -2.72, -2.69, -2.53, -1.71, -1.36):
        for x, sign in ((103.88, 1), (105.52, -1)):
            assert len(cast(lining, 0, y, z, x-.016, x+.016, sign)), ('open cheek', x, y, z)
    for x in np.linspace(103.89, 105.51, 10):
        assert len(cast(lining, 2, x, y, -1.301, -1.289, -1)), ('unlined head', x, y)
        if y < -10.89:
            assert len(cast(lining, 2, x, y, -3.527, -3.519, 1)), ('lost sill', x, y)


stair = fabric('GlassTurn')
turn = stair[:, :, :3]
closed(turn)


def joint(f, y, sign, area):
    # Contact faces partition the frame; no coincident strips under a
    # wearing face, and no bevel running through the common plane.
    edge = f[(f[:, :, 1] == np.float32(y)).all(1)].astype(float)
    a, b, c = edge.transpose(1, 0, 2)
    areas = np.cross(b-a, c-a)[:, 1]*sign*.5
    assert min(areas) > 0 and abs(areas.sum()-area) < .00004, ('joint overlap or gap', y, sign)


joint(lining, -11.18, -1, 1.92*2.78-1.64*2.22)
joint(turn, -11.18, 1, 1.84*3.13-1.64*2.22)
assert not len(hits(turn, np.add(neck[0], .00001), np.subtract(neck[1], .00001))), 'blocked collar'


def near(f, low, high):
    return f[((f.min(1) <= high) & (f.max(1) >= low)).all(1)]


def top(f, x, y, height):
    return max(cast(f, 2, x, y, height-.04, height+.04, 1), default=-100.)


# Check both noses from below as well as the wearing face above. A ramp or
# a flight shifted back one tread must not satisfy the projected boot test.
samples = []
tracks = []
flights = [(105.58, 1, 9, -12.60, -3.52), (108.82, -1, 15, -14.15, -2.08)]
for origin, direction, n, centre, base in flights:
    for i in range(n):
        nose = origin + direction*.36*i
        x, X = sorted((nose, nose+direction*.36))
        z = base + .16*(i+1)
        block = near(turn, (x-.003, centre-.56, z-.20), (X+.003, centre+.56, z+.03))
        for y in (centre-.49, centre, centre+.49):
            heel = nose+direction*.22
            bearing = cast(block, 2, heel, y, z-.20, z-.14, 1)
            bottom = cast(block, 2, heel, y, z-.20, z-.14, -1)
            assert len(bearing) and len(bottom) and max(bearing) >= min(bottom), 'unbedded stair'
        for y in np.linspace(centre-.54, centre+.54, 11):
            assert len(cast(block, 0, y, z-.092, nose-.002, nose+.002, -direction)), ('no riser', i, y)
            for depth in (.07, .18, .29):
                delta = top(block, nose+direction*depth, y, z)-z
                assert -.009 < delta < .003, ('missing tread', nose, y, z, delta)
                samples.append(delta)
        tracks.append([z-top(block, nose+direction*.075, centre+direction*offset, z)
                       for offset in (-.48, -.254, .138, .48)])
        assert not len(hits(turn, (x+.004, centre-.56, z+.035), (X-.004, centre+.56, z+2.20)))
print('9 + 15 rises;', len(samples), 'boot samples; residual mm', np.round([min(samples)*1000, max(samples)*1000], 3))
# Two unequal hollows at the lip, not two painted stripes. The replacement
# has not yet worn down to its neighbours; the joints stop at the wall.
repair = 9+11
wear = np.delete(np.array(tracks), repair, axis=0)
assert max(tracks[repair]) < .001 and np.min(wear[:, 2]) > .0044, 'loaded path'
assert (wear[:, 1] > wear[:, 0]+.001).all() and (wear[:, 2] > wear[:, 1]).all(), 'return track'


def survey(x, y):
    # Sole switches at a nose. The eye is halfway up that rise at the
    # same instant and travels continuously across the two level turns.
    if x < 103.42:
        return .32, .32
    origin, direction, n, _, z = flights[int(y < -13.36)]
    run = (x-origin)*direction/.36
    lift = z+.16*min(n, max(0., run+.5))
    return z+.16*min(n, max(0, np.floor(run+1.0000001))), lift


route = [(104.70, -9.93), (104.70, -12.60), (109.69, -12.60),
         (109.69, -14.15), (101.16, -14.15), (101.16, -13.10)]
work = np.concatenate((turn, near(room, (100., -11.19, -4.), (111., -9., 4.))))
walking = []
for a, b in zip(route, route[1:]):
    lane = near(work, (*np.minimum(a, b)-.60, -4.), (*np.maximum(a, b)+.60, 3.40))
    lo, hi = lane.min(1), lane.max(1)
    line = np.linspace(a, b, int(np.ceil(np.linalg.norm(np.subtract(a, b))/.04))+1)
    for (x, y), (X, Y) in zip(line, line[1:]):
        sole, lift = survey(x, y)
        _, end_lift = survey(X, Y)
        assert abs(end_lift-lift) < .018
        # A boot astride an arris must still find its own level on one side.
        for offset in (-.12, .0, .12):
            u, v = (x+offset, y) if x == X else (x, y+offset)
            foot = lane[((lo <= (u+.075, v+.075, sole+.04)) & (hi >= (u-.075, v-.075, sole-.04))).all(1)]
            h = max(top(foot, u+dx, v+dy, sole) for dx, dy in
                    ((0., 0.), (.07, .04), (-.07, .04), (.07, -.04), (-.07, -.04)))
            assert -.023 < h-sole < .005, ('lost boot', u, v, sole, h)
            walking.append(h-sole)
        # Continuous over each short interval, including corner overshoot.
        # Test extra side and head separately. Ankles follow steps, not a
        # .84 m long flat plank; tread clearances were tested individually.
        for radius, height in ((.42, 2.2199), (.5799, 2.08)):
            ankle = .36 if x != X else .035
            low = [min(x, X)-radius, min(y, Y)-radius, min(lift, end_lift)+ankle]
            high = [max(x, X)+radius, max(y, Y)+radius, max(lift, end_lift)+height]
            broad = lane[((lo < high) & (hi > low)).all(1)]
            assert not len(hits(broad, low, high)), ('occupied shoulder or eye', low, high)
print('Route support', len(walking), 'residual mm', np.round([min(walking)*1000, max(walking)*1000], 3))


# Only one exit from the landing, due north. Check its full section, not
# just a sample on the centre line. No upstand, second flag or hanging lip.
landing = near(turn, (100., -13.5, -.1), (102.5, -13.09, 3.4))
assert not len(hits(landing, (100.31001, -13.41, .32001), (101.93999, -13.09, 3.11999)))
joint(turn, -13.10, 1, 3.32*3.40-1.63*2.80)
for y in (-13.10001, -13.19, -13.25):
    for x in np.linspace(100.311, 101.939, 31):
        for z, sign in ((.32, 1), (3.12, -1)):
            assert len(cast(landing, 2, x, y, z-.00001, z+.00001, sign)) == 1, ('street seam', x, y, z)
    for z in np.linspace(.321, 3.119, 17):
        for x, sign in ((100.31, 1), (101.94, -1)):
            assert len(cast(landing, 0, y, z, x-.00001, x+.00001, sign)), ('street jamb', x, y, z)


# Coverage of both flights, including the partition (neither flight is a
# balcony). Project only onto the leaf belonging to the current tread.
for origin, direction, n, centre, base in flights:
    w = .76 if direction > 0 else .79
    for i in range(n):
        z = base+.16*(i+1)
        x = origin+direction*.36*(i+.5)
        bay = near(turn, (x-.18, centre-w, z-.20), (x+.18, centre+w, z+2.71))
        for u in (x-.166, x, x+.166):
            for h in (.02, .38, 1.16, 1.62, 2.45):
                for side in (-1, 1):
                    edge = centre+side*w
                    a, b = sorted((edge, edge-side*.18))
                    assert len(cast(bay, 1, z+h, u, a-.00001, b+.00001, -side)), ('missing leaf', u, edge, z+h)
            for y in (centre-.54, centre, centre+.54):
                assert len(cast(bay, 2, u, y, z+2.49, z+2.55, -1)), ('open soffit', u, y)

# Recesses have daylight through the mouth, a level seat, and a back wall
# at least 30 mm thick. No mounting clearance assumed outside these boxes.
for axis, u, face, bottom in ((1, 104.59, -13.18, -2.24), (0, -13.365, 110.38, -.84),
                              (1, 101.37, -14.76, 1.57)):
    s = 1 if axis else -1
    a, b = sorted((face+.05*s, face-.124*s))
    xy = [(u-.20, u+.20), (u-.20, u+.20)]
    xy[axis] = a, b
    assert not len(hits(turn, (xy[0][0], xy[1][0], bottom+.001),
                         (xy[0][1], xy[1][1], bottom+.49))), ('blocked niche', u)
    x, y = (u, face-.064) if axis else (face+.064, u)
    assert len(cast(turn, 2, x, y, bottom-.00001, bottom+.00001, 1)), ('no seat', x, y)
    a, b = sorted((face-.15001*s, face-.125*s))
    v, w = (bottom+.3, u) if axis else (u, bottom+.3)
    assert len(cast(turn, axis, v, w, a, b, s)), ('open back', x, y)

# Bound every touched cell with its four corners, not just the vertices.
cave = np.fromfile(root/'Content/Field/Tongue.cave', '<i2', offset=24).reshape(609, 193, 2)*.01
for name, f in [('pass changes', np.concatenate((fragments, lining))), ('turn', turn)]:
    lo, hi = f.min(1).astype(float), f.max(1).astype(float)
    bounds = np.floor(np.c_[lo[:, :2], hi[:, :2]]*4+96).astype(int)
    spans, row = np.unique(bounds, axis=0, return_inverse=True)
    low = np.full(len(spans), np.inf)
    high = np.full(len(spans), -np.inf)
    np.minimum.at(low, row.ravel(), lo[:, 2])
    np.maximum.at(high, row.ravel(), hi[:, 2])
    cover = sole = np.inf
    for k, (i, j, I, J) in enumerate(spans):
        assert i >= 84 and j >= 0 and I < 608 and J < 192
        cells = cave[i:I+2, j:J+2]
        cover = min(cover, cells[:, :, 0].min()-high[k])
        sole = min(sole, low[k]-cells[:, :, 1].max())
    assert cover > .325 and sole > .165, (name, cover, sole)
    print(name, 'triangles', len(f), 'minimum cover/bed (m)', np.round([cover, sole], 5))
