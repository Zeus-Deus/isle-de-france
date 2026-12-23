"""The washhouse's southern service door and the stair to the dry street.

Metres in the measuring hall frame. WashPass replaces (never overlays)
Undercroft; the ordinary room remains available without the street.
"""
from hashlib import sha256
import numpy as np
from cistern import Yard, stone, tint, ROCK, STONE, CUT
from undercroft import street


# Yard part -> first triangle and digest of its indexed survey corners.
# Index alone isn't enough: re-coursing the wall could move a pier here.
_WALL = {
    96:  (14796, 'c9400f6e0493b3de98c3a6c074526410a843621b459b408fa28c43a26e019532'),
    238: (39424, '7964def037a575cde45e40c191143176b70e922d761b2643d0bde7acf7129a89'),
    239: (39592, '35e63f1f625d9f2de763e801e507d732709b6aeef874230d509d14e481ba69b8'),
    241: (39956, '0edae53b02d38728f58819b3cfcffb2060d18031a01d79eb23ee0ac22364172f'),
    242: (40152, 'f00140f9308d070d8bf72080452805d16f76f93eeba1c4b851a9d3565eb73bd5'),
    244: (40516, '659709056289dd29de3e10c3b3b720e8fdff96b13753987fa9d5f59935f388d8'),
    245: (40684, '8c521c326069ed5ff6a68e052ba9eff3bf91a0f650e42cf798fbffee92742ecb'),
}
_PLANES = ((0, 103.80), (0, 105.60), (2, -3.58), (2, -1.22))


def _bisect(poly, axis, level):
    """Keep both halves, interpolating colour and softness with the cut."""
    low, high = [], []
    a = poly[-1]
    for b in poly:
        u, v = a[axis]-level, b[axis]-level
        if u*v < 0:
            edge = a + (b-a)*(u/(u-v))
            edge[axis] = level
            low.append(edge)
            high.append(edge)
        if v <= 0:
            low.append(b)
        if v >= 0:
            high.append(b)
        a = b
    return [side for side in (low, high) if len(side) >= 3]


def _cap(edges, i):
    # One chipped arris folds back across the fan to the centre. Peel
    # convex ears instead, keeping even the short, collinear bed seams.
    chain = {tuple(a[:3].round(9)): b for a, b in edges}
    loop = [edges[0][0]]
    while len(loop) < len(edges):
        loop.append(chain.pop(tuple(loop[-1][:3].round(9))))
    axis = _PLANES[i][0]
    uv = [(axis+1) % 3, (axis+2) % 3][::(-1 if i % 2 else 1)]

    def area(a, b, q):
        return (b[0]-a[0])*(q[:, 1]-a[1]) - (b[1]-a[1])*(q[:, 0]-a[0])

    while len(loop) > 2:
        q = np.array(loop)[:, uv]
        for j in range(len(loop)):
            a, b, c = q[j-2], q[j-1], q[j]
            if area(a, b, c[None])[0] <= 1.e-10:
                continue
            inside = np.minimum.reduce([area(a, b, q), area(b, c, q), area(c, a, q)])
            if (inside >= -1.e-10).sum() == 3:
                yield loop[j-2], loop[j-1], loop[j]
                loop.pop(j-1)
                break
        else:
            raise ValueError('Unclosed washhouse reveal')


def _notch(p, t, c, softness):
    # Each selected stone lies wholly between the two depth limits. Partition
    # across *all* four planes, even outside the hole, to avoid T junctions.
    assert p[:, 1].min() > -11.12 and p[:, 1].max() < -10.24
    corners = np.column_stack((p, c, softness))
    kept, reveal = [], [[] for _ in _PLANES]
    for ids in t:
        pieces = [corners[ids]]
        for axis, level in _PLANES:
            pieces = [q for poly in pieces for q in _bisect(poly, axis, level)]
        for poly in pieces:
            x, _, z = np.mean(poly, axis=0)[:3]
            if 103.80 < x < 105.60 and -3.58 < z < -1.22:
                for a, b in zip(poly, poly[1:]+poly[:1]):
                    for edges, (axis, level) in zip(reveal, _PLANES):
                        if a[axis] == b[axis] == level:
                            edges.append((a, b))
            else:
                kept.extend((poly[0], a, b) for a, b in zip(poly[1:], poly[2:]))

    # Cap each member separately. The outline at a head/jamb intersection
    # has two open chains; pair their ends along the depth of the wall.
    for i, edges in enumerate(reveal):
        if not edges:
            continue
        start = {tuple(a[:3].round(9)): a for a, b in edges}
        end = {tuple(b[:3].round(9)): b for a, b in edges}
        pending = start.keys() - end.keys()
        for k in sorted(end.keys() - start.keys()):
            mate, = [j for j in pending if j[::2] == k[::2]]
            edges.append((end[k], start[mate]))
        kept.extend(_cap(edges, i))
    data, indices = np.unique(np.round(np.vstack(kept), 9), axis=0, return_inverse=True)
    return data[:, :3], indices.reshape(-1, 3), data[:, 3:7], data[:, 7]


def _open(g):
    offsets = np.cumsum([0]+[len(p) for p, *_ in g.parts])
    first = np.cumsum([0]+[len(t) for _, t, *_ in g.parts])
    for i, (face, digest) in _WALL.items():
        p, t, _, _ = g.parts[i]
        if first[i] != face or sha256(p[t-offsets[i]].astype('<f4').tobytes()).hexdigest() != digest:
            raise ValueError(f'Washhouse stone {i} moved; resurvey the south end')
    parts, count = [], 0
    for i, (p, t, c, s) in enumerate(g.parts):
        t = t-offsets[i]
        if i in _WALL:
            p, t, c, s = _notch(p, t, c, s)
        parts.append((p, t+count, c, s))
        count += len(p)
    g.parts, g.count = parts, count


LIME = (.376, .318, .221, .3)
BASALT = (.114, .123, .117, .1)


def _block(g, x, X, y, Y, z, Z, mat=ROCK):
    """Square beds and backing. No inset at the joints under the facing."""
    assert x < X and y < Y and z < Z
    rings = [[(x, y, h), (X, y, h), (X, Y, h), (x, Y, h)] for h in (z, Z)]
    g.skin(rings, mat, [[.64], [.86]], soft=0.)


def _sill(g):
    # Scribe to the south edge of the old flags where they emerge from
    # bed. Bridge the two narrow grout joints, not the top of a flag.
    rim = []
    for p, t, _, _ in g.parts[1:4]:
        a = p[t-t.min()]
        b = np.roll(a, 1, axis=1)
        crossing = (a[:, :, 2] < -3.535) & (b[:, :, 2] >= -3.535)
        a, b = a[crossing], b[crossing]
        w = (-3.535-a[:, 2])/(b[:, 2]-a[:, 2])
        edge = a+(b-a)*w[:, None]
        rim.extend(edge[edge[:, 1] < -10.875, :2])
    u, v = np.array(sorted(map(tuple, rim))).T
    x = np.r_[103.869, u[(u > 103.869) & (u < 105.531)], 105.531]
    y = np.interp(x, u, v)-.001
    # A thin stone keyed down into the surviving wall plinth. The entire
    # front bears directly on the old bed, which runs to about -10.972.
    _block(g, 103.80, 105.60, -11.18, -10.968, -3.58, -3.535)
    _block(g, 103.80, 105.60, -11.18, -11.075, -3.86, -3.58)
    rings = [[(a, b, -3.535), (a, b, -3.525), (a, b-.012, -3.520),
              (a, -11.12, -3.520), (a, -11.18, -3.52), (a, -11.18, -3.535)]
             for a, b in zip(x, y)]
    g.skin(rings, CUT, [.57, .81, 1.16, 1., .89, .58], soft=.24)


def _line(g):
    _sill(g)
    # The return of the backing beds into the uneven rear of the old
    # wall, not just into the shoulder of the new porch at -11.18.
    for x, X in ((103.74, 103.80), (105.60, 105.66)):
        _block(g, x, X, -11.18, -11.075, -3.86, -1.08)
    _block(g, 103.80, 105.60, -11.18, -11.075, -1.22, -1.08)
    _block(g, 103.80, 105.60, -11.18, -10.322, -1.30, -1.22, CUT)
    stone(g, 103.78, 105.62, -10.386, -10.29, -1.298, -1.197, CUT, .012)
    # Short re-facing stones pick up both of the original course lines.
    # A pale lime graft mends the broken lower corner of the west cheek.
    for west, x, X in ((True, 103.80, 103.88), (False, 105.52, 105.60)):
        a, b = (x, X-.011) if west else (x+.011, X)
        _block(g, a, b, -11.18, -10.343, -3.535, -1.30, STONE)
        # Square return against the porch. Stop the soft arris short so
        # the two mating planes have the same corners and clear section.
        u, v = (b, X) if west else (x, a)
        _block(g, u, v, -11.18, -11.154, -3.52, -1.30, CUT)
        joints = [-3.535, -2.69, -1.71, -1.30]
        for i, (z, Z) in enumerate(zip(joints, joints[1:])):
            start = -2.505 if west and i == 1 else z
            stone(g, x, X, -11.161, -10.314, start, Z, CUT, .011, detail=2)
        if west:
            stone(g, x-.008, X, -11.161, -10.30, -2.692, -2.505, LIME, .015, detail=3)
            stone(g, x-.012, X-.006, -10.41, -10.303, -2.807, -2.673, tint(LIME, .88),
                  .014, tilt=.036, detail=2)


def _tread(g, nose, sign, y, width, z, i, new):
    # In the ascending frame a full basket rides on the left. The lighter
    # return track drifts nearer the wall. Neither is painted on the riser.
    s = np.linspace(-width, width, 27)
    s[1:-1] += g.r.uniform(-.011, .011, len(s)-2)
    foot = np.exp(-((s-.138-.036*np.sin(i*1.17))/.163)**2)
    foot += .63*np.exp(-((s+.254-.022*np.sin(i*.87))/.132)**2)
    grit = g.r.random(len(s))
    chip = (.002*grit+.016*grit**8)*(1.-.65*foot)
    rub = .0059*foot+.0008*grit
    # Section: rise, run, value, loss of arris, wear under the ball of the foot.
    front = [(-.195, 0., .53, 0., 0.), (-.105, 0., .74, 0., 0.),
             (-.048, .001, .84, .21, 0.), (-.024, .003, 1.11, .76, .23),
             (-.010, .010, 1.32, 1., .52), (-.003, .026, 1.23, .64, .77),
             (0., .065, 1.08, .11, 1.)]
    back = [(0., .173, 1., .0, .91), (0., .312, .96, .0, .65),
            (-.002, .353, .84, .0, .48), (-.007, .36, .65, .0, .24),
            (-.195, .36, .54, .0, 0.)]

    def dress(section, mat):
        rings, colour = [], []
        for h, u, tone, loss, wear in section:
            setback = .009*foot*loss
            if new and .10 < u < .12:
                # Slight dog-leg where the new key follows the broken edge.
                setback = .018*np.clip((s+.05)*7., 0., 1.)
            run = nose+sign*(u+chip*loss+setback)
            rise = z+h-.44*chip*loss-rub*wear
            rings.append(np.c_[run, y+sign*s, rise])
            colour.append(tone*(.96+.185*foot*wear-.13*grit**6))
        g.skin(np.stack(rings, 1), mat, np.stack(colour, 1), soft=.42)

    basalt = tint(BASALT, g.r.uniform(.83, 1.13))
    if not new:
        dress(front+back, basalt)
    else:
        # A fresh strip of blue-grey stone let into the twelfth return
        # tread. A sharp quirk behind it is visible on the way down.
        dress([(-.195, .108, .56, 0., 0.), (-.004, .108, .72, 0., .25),
               (0., .116, .91, 0., .81)]+back, basalt)
        chip *= .093
        rub *= .12
        dress(front[:2]+[(-.010, 0., 1., .25, 0.), (-.001, .008, 1.24, .81, .3),
                         (0., .102, 1.05, 0., 1.), (-.004, .108, .87, 0., 1.),
                         (-.195, .108, .53, 0., 0.)], (.196, .221, .211, .1))


def _flight(g, origin, sign, n, y, width, base):
    for i in range(n):
        nose = origin+sign*.36*i
        x, X = sorted((nose, nose+sign*.36))
        z = base+.16*(i+1)
        _block(g, x, X, y-width, y+width, base-.30, z-.177)
        _tread(g, nose, sign, y, width-.092, z, i, sign < 0 and i == 11)
    for i in range(n):
        x, X = sorted((origin+sign*.36*i, origin+sign*.36*(i+1)))
        z = base+.16*(i+1)
        # A stepped roof rather than a second high room. The adjoining
        # slabs share 20 mm of end bearing above each soffit.
        _block(g, x, X, y-width, y+width, z+2.53, z+2.71, tint(STONE, .72))
        stone(g, x+.002, X-.002, y-width+.05, y+width-.05,
              z+g.r.uniform(2.512, 2.521), z+2.617, ROCK if i % 4 else STONE, .016, detail=0)
        for side in (-1, 1):
            a, b = sorted((y+side*width, y+side*(width-.125)))
            _block(g, x, X, a, b, z-.19, z+2.53)
    x, X = sorted((origin, origin+sign*n*.36))
    # Long tilted face beds, picked back to the rake of the stair. The
    # lower and upper courses both bury their ends in the stepping cores.
    for side in (-1, 1):
        edge = y+side*width
        a, b = sorted((edge-side*.075, edge-side*.18))
        _face(g, x, X, a, b, base+.08, [0., .38, .95, 1.33, 1.83, 2.31, 2.56],
              rake=sign*.16/.36, pivot=origin)


def _face(g, x, X, y, Y, z, courses, rake=0., pivot=0.):
    along_x = X-x > Y-y
    a, b = (x, X) if along_x else (y, Y)
    for row, (low, high) in enumerate(zip(courses, courses[1:])):
        count = max(1, round((b-a)/g.r.uniform(.78, 1.37)))
        marks = np.linspace(a, b, count+1)
        marks[1:-1] += g.r.uniform(-.2, .2, count-1)
        for u, v in zip(marks, marks[1:]):
            joints = (u+.003, v-.003, y, Y) if along_x else (x, X, u+.003, v-.003)
            mat = BASALT if not row else (CUT if g.r.random() < .18 else STONE)
            stone(g, *joints, z+low, z+high-.003, tint(mat, g.r.uniform(.78, 1.07)),
                  g.r.uniform(.014, .029), detail=int(g.r.random() < .34))
            if rake:
                p = g.parts[-1][0]
                p[:, 2] += rake*(p[:, 0]-pivot)


def _flags(g, x, X, rows, z):
    # Stagger the heads of the flags. Mortar sits 14 mm down at open joints.
    for y, Y in zip(rows, rows[1:]):
        marks = np.linspace(x, X, round((X-x)/.89)+1)
        marks[1:-1] += g.r.uniform(-.22, .22, len(marks)-2)
        for a, b in zip(marks, marks[1:]):
            mat = CUT if g.r.random() < .25 else BASALT
            stone(g, a+.003, b-.003, y+.002, Y-.002, z-.164, z-g.r.uniform(.0003, .0016),
                  mat, .011, level=True, detail=2)


def _decks(g):
    _block(g, 103.74, 105.58, -13.36, -11.18, -3.88, -3.534)
    _flags(g, 103.74, 105.58, [-13.36, -12.56, -11.746, -11.398], -3.52)
    _block(g, 103.88, 105.52, -11.398, -11.18, -3.534, -3.52, STONE)
    _block(g, 108.82, 110.56, -14.94, -11.84, -2.42, -2.094)
    _flags(g, 108.82, 110.56, [-14.94, -14.201, -13.59, -12.78, -11.84], -2.08)
    _block(g, 100.10, 103.42, -14.94, -13.10, -.02, .306)
    _flags(g, 100.10, 103.42, [-14.94, -14.215, -13.436], .32)

    # Street joint. Everything here stops at the north face, Y = -13.10.
    # The next bay provides all four returns beyond it, not another sill.
    _block(g, 100.31, 101.94, -13.436, -13.10, .306, .32, CUT)
    _block(g, 100.10, 100.31, -13.436, -13.10, .306, 3.12, STONE)
    _block(g, 101.94, 103.42, -13.48, -13.10, .306, 3.12, STONE)
    _block(g, 100.10, 103.42, -14.94, -13.10, 3.12, 3.38)


def _lamp_wall(g, a, b, face, floor, ceiling, centre, seat, east=False):
    """A dry pocket in a 180 mm wall. Face points +Y or -X."""
    def span(u, v, d, D):
        return (face+d, face+D, u, v) if east else (u, v, face-D, face-d)

    # Leave continuous stone behind the lamp. The asymmetric joints on
    # the flanks die into the hood, not through the bed of the pocket.
    _block(g, *span(a, b, .142, .18), floor-.09, ceiling)
    l, r = centre-.26, centre+.26
    for u, v in ((a, l), (r, b)):
        _block(g, *span(u, v, .04, .15), floor-.09, ceiling)
        _face(g, *span(u, v, 0., .09), floor, [0., .52, .94, seat-floor, seat-floor+.61, ceiling-floor])
    _block(g, *span(l, r, .05, .15), floor-.09, seat-.06)
    _face(g, *span(l, r, 0., .09), floor, [0., .37, .82, seat-floor-.07])
    _block(g, *span(l-.023, r+.023, 0., .15), seat-.086, seat, CUT)
    _block(g, *span(l, r, .03, .15), seat+.61, ceiling)
    stone(g, *span(l-.094, r+.094, 0., .123), seat+.56, seat+.72, tint(CUT, .76), .022)
    stone(g, *span(l+.006, r-.006, .004, .12), seat+.715, ceiling, ROCK, .018)
    for u, v in ((l, l+.036), (r-.036, r)):
        stone(g, *span(u, v, .002, .149), seat-.014, seat+.629, CUT, .008)
    # Soot on the back of the niche. The dark plume leans a little in
    # the draught; leave 130 mm clear for the lamp, including its foot.
    rings, tone = [], []
    for z in (-.01, .16, .30, .45, .64):
        front = np.linspace(r, l, 9)
        # Leave the two narrow end caps flat across their fan centres.
        depth = .135 + (.003 if 0. < z < .6 else 0.)*np.sin(21*front+9*z)
        bed = [(l, .15), (r, .15), *zip(front, depth)]
        rings.append([(face+d, u, seat+z) if east else (u, face-d, seat+z) for u, d in bed])
        stain = np.exp(-((front-centre+.066*z)/(.07+.14*z))**2)
        tone.append(np.r_[.4, .4, .83-.61*stain*np.clip(3.2*z, 0., 1.)])
    g.skin(rings, tint(STONE, .78), tone, soft=.16)


def _turns(g):
    # Throat. Keep the full width of the reveal to -11.58 before the
    # cheeks thicken; tie the low collar into the higher porch ceiling.
    _block(g, 103.74, 105.58, -13.36, -11.18, -1., -.75)
    _block(g, 103.88, 105.52, -11.42, -11.18, -1.30, -1., STONE)
    for a, b in ((103.74, 103.88), (105.52, 105.58)):
        _block(g, a, b, -11.58, -11.18, -3.534, -1., STONE)
    _block(g, 103.74, 103.87, -13.27, -11.58, -3.60, -1.)
    _block(g, 105.40, 105.58, -12.02, -11.58, -3.60, -1., STONE)
    _face(g, 103.81, 103.92, -13.25, -11.58, -3.52, [0., .38, .93, 1.61, 2.03, 2.54])
    _lamp_wall(g, 103.74, 105.58, -13.18, -3.52, -1., 104.59, -2.24)

    # The east wall receives both flights. No cheek or raised threshold
    # crosses the turning square, even at the end of the middle partition.
    _block(g, 108.82, 110.56, -14.94, -11.84, .45, .68)
    for y, Y in ((-14.94, -14.76), (-12.02, -11.84)):
        _block(g, 108.82, 110.50, y+.024, Y-.024, -2.18, .45)
        _face(g, 108.82, 110.45, y, Y, -2.08, [0., .45, 1.06, 1.44, 2.07, 2.58])
    _lamp_wall(g, -14.94, -11.84, 110.38, -2.08, .45, -13.365, -.84, east=True)

    # High bay. Drop one head over the last tread to catch the lower
    # roof; the street soffit itself stays flat, all the way to the seam.
    _block(g, 103.22, 103.42, -14.94, -13.36, 2.85, 3.18, STONE)
    _block(g, 100.10, 100.23, -14.87, -13.41, .24, 3.12)
    _face(g, 100.18, 100.28, -14.84, -13.436, .32, [0., .51, 1.13, 1.69, 2.33, 2.82])
    _lamp_wall(g, 100.10, 103.42, -14.76, .32, 3.12, 101.37, 1.57)
    _face(g, 101.94, 103.42, -13.54, -13.44, .32, [0., .41, 1.01, 1.54, 2.03, 2.47, 2.82])


def build(lib):
    g = Yard(3122)
    street(g)
    _open(g)
    _line(g)
    g.emit(lib, 'SM_WashPass')
    g = Yard(5209)
    _flight(g, 105.58, 1, 9, -12.60, .76, -3.52)
    _flight(g, 108.82, -1, 15, -14.15, .79, -2.08)
    _decks(g)
    _turns(g)
    g.emit(lib, 'SM_GlassTurn')
