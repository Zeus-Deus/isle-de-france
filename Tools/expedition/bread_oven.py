"""Glass Row. The last round is cooling, the door still pinned back.

Metres in the measuring hall; build the masonry and tools relative to the
centreline of the mouth. The moving loaf has its own origin on the sole.
"""
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from numpy import cos, sin, exp, pi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, mesh
from bread_crumb import bake
from cistern import Yard, stone, tint
from hardware import Kit
from hearth_stock import X, Z, plank, turned, rod, band, bend, stain, IRON, BLACK, OAK, HONEY, DARK


ORIGIN = np.array([98., -15.115, 0])
DECK = 1.335
SPRING = 1.535
LIME = (.535, .445, .322, .9)
JOINT = (.123, .098, .075, .3)
CLINKER = (.214, .078, .041, .5)
FIRE = (.305, .143, .075, .5)
ASH = (.156, .144, .125, .3)
RUST = ('82432a', .75, .19, .62)
STEEL = ('8d8a76', .43, .58, .48)
ELM = ('b77c48', .65, .0, .63)
FLOUR = ('ead7af', .82, .0, .36)


def fade(x):
    return np.clip(x, 0, 1)


@lru_cache(None)
def boundary(m, n, k):
    """Six faces of a lattice with a single vertex on each mitre."""
    ids = np.arange(m*n*k).reshape(m, n, k)
    faces = []
    for i in range(3):
        q = ids.transpose(i, (i+1) % 3, (i+2) % 3)
        t = mesh.grid(*q.shape[1:])
        faces.extend((q[0].ravel()[t[:, ::-1]], q[-1].ravel()[t]))
    points, t = np.unique(np.vstack(faces).ravel(), return_inverse=True)
    return np.unravel_index(points, ids.shape), t.reshape(-1, 3)


def block(g, bounds, mat, bevel=.008, samples=(2, 2, 2), *, wear=.5, warp=None):
    """Tool a clay or stone blank, then bed it flat or bend it to a voussoir."""
    lo, hi = np.array(bounds).reshape(3, 2).T
    size = hi-lo
    r = min(bevel, .22*min(size))
    axes = [np.r_[0., np.linspace(r, s-r, count), s] for s, count in zip(size, samples)]
    idx, t = boundary(*(len(a) for a in axes))
    p = np.column_stack([a[i] for a, i in zip(axes, idx)])
    q = np.clip(p, r, size-r)
    d = (p-q)/r
    unit = mesh.unit(d)
    flake = wear*g.r.random(len(p))**6
    excess = abs(d).sum(1)-1
    p = lo+q+r*unit*(1-flake[:, None]*(.24+.18*excess[:, None]))
    shade = (1+.045*excess-.28*flake)*g.r.uniform(.925, 1.066, len(p))
    if warp:
        p, shade = warp(*p.T, shade)
    g.add(p, t, mat, shade, .47)


def foundation(g):
    # The table end has been whitewashed more recently than the hot end.
    block(g, (.759, 1.565, -.929, .584, .32, 1.224), JOINT, .012, wear=0)
    courses = [.32, .518, .731, .918, 1.118, 1.226]
    for i, (z, top) in enumerate(zip(courses, courses[1:])):
        end = -.938
        seams = [-.719, -.37, .1, .406] if i % 2 else [-.565, -.112, .241]
        for y in list(seams+g.r.uniform(-.055, .055, len(seams)))+[.595]:
            x = .735+g.r.uniform(-.009, .009)-.022*(i == 0)
            mat = tint(ASH, g.r.uniform(.69, 1.14))
            if i == 4:
                mat = tint(CLINKER, g.r.uniform(.79, 1.32))
            block(g, (x, 1.589, end+.0015, y-.0015, z, top-.002), mat,
                  .009 if i else .013, (3, 5, 3), wear=.98)
            p, _, c, _ = g.parts[-1]
            u, v, h = p.T
            h += .004*sin(v*9+z)+.002*cos(14*u+v*8)
            h[h < .328] = .32
            u += .002*sin(22*h+8*v)
            wash = fade(1.02-abs(v-.43)*.68+.21*sin(14*h+6*v)+.25*sin(23*v-9*h))
            wash *= fade(3*(h-.43))*fade(10*(1.17-h))
            c[:, :3] += wash[:, None]*(np.array(LIME[:3])*.76-c[:, :3])
            end = y
    # Splayed shoulders carry the projecting stone lip.
    for y in (-.721, -.29, .306):
        def slope(x, v, z, s):
            return np.c_[x+.71*(1.221-z), v, z], s
        block(g, (.59, .855, y-.074, y+.074, .977, 1.225), ASH, .012, warp=slope)


def sill(g):
    # One uninterrupted insertion path through the reveal. Repeated passes
    # abrade the centre, leaving dark, unswept corners and a rounded nose.
    def worn(x, y, z, s):
        lane = exp(-((y+.015-.045*(x-.77))/.214)**4)
        nose = exp(-((x-.59)/.093)**2)
        score = 0.
        for start, tangent in ((-.111, .14), (.081, -.043), (.109, -.07), (-.072, .051)):
            score += exp(-((y-start-tangent*(x-.73))/.008)**2)
        top = fade((z-1.304)/.020)
        z -= top*(.004*lane*(.56+.44*nose)+.0017*score+.004*lane*nose)
        x += .007*nose*lane+.002*nose*sin(71*y)
        # A hotter patch on the service side and the two old seating beds.
        hot = exp(-((x-1.11)/.19)**2-((y+.196)/.117)**2)
        smut = fade((abs(y)-.195)*9)*fade((x-.65)*6)
        light = .78+.48*lane-.32*score+.12*nose-.72*fade((x-.79)*1.63)
        light *= (1-.58*hot)*(1-.69*smut)
        return np.c_[x, y, z], s*light
    block(g, (.562, 1.586, -.395, .395, 1.219, DECK), (.257, .202, .157, .3),
          .016, (19, 57, 3), warp=worn)
    points, faces, *_ = g.parts[-1]
    glides(g, points[faces-(g.count-len(points))])
    for y, v in ((-.956, -.67), (-.668, -.397), (.397, .605)):
        block(g, (.581, 1.591, y, v, 1.217, DECK), (.24, .179, .129, .3),
              .012, (5, 5, 2), wear=.75)


def glides(g, deck):
    # Insert worn lines relative to the *triangulated* bed, not its guide
    # surface. A narrow, polished track in the mouth, finer retreats either
    # side; the dark cross joints stop at the reveal.
    rng = np.random.default_rng(513)
    a, b, c = deck[deck[:, :, 2].min(1) > 1.31].transpose(1, 0, 2)
    d, e = b-a, c-a
    det = d[:, 0]*e[:, 1]-d[:, 1]*e[:, 0]
    det = np.where(abs(det) < 1.e-11, 1, det)

    def level(x, y):
        px, py = x-a[:, 0], y-a[:, 1]
        u, v = (px*e[:, 1]-py*e[:, 0])/det, (py*d[:, 0]-px*d[:, 1])/det
        return (a[:, 2]+u*d[:, 2]+v*e[:, 2])[(u >= 0) & (v >= 0) & (u+v <= 1)].max()

    def trace(x, y, width, material):
        line = np.c_[x, y, [level(u, v) for u, v in zip(x, y)]]
        perp = mesh.unit(np.cross(np.gradient(line, axis=0), Z))
        side = perp*np.asarray(width).reshape(-1, 1)
        lip = line+.00048*Z
        # The top of the triangular section is a shallow strip, with the
        # third edge bedded inside the slab along its full length.
        rings = np.stack((lip-side, lip+side, line-.0018*Z), axis=1)
        g.skin(rings, material, rng.uniform(.72, 1.04, rings.shape[:2]), soft=.1)

    for x in (1.019, 1.309):
        y = np.linspace(-.35, .35, 44)
        trace(x+.001*sin(15*y), y, .0022, tint(JOINT, .32))
    for i, y in enumerate((-.151, -.128, -.121, -.113, -.089, -.08, -.048, .053, .067,
                            .084, .089, .119, .123, .142, .154)):
        x = np.linspace(rng.uniform(.603, .745), rng.uniform(.82, 1.068), 13)
        width = rng.uniform(.0006, .00165)*(.12+sin(np.linspace(0, pi, len(x))))
        trace(x, y+rng.uniform(-.135, .12)*(x-.61)+.0022*sin(12*x+i), width,
              tint(ASH, .79) if i % 3 else (.394, .321, .239, .3))
    # Dust that the peel didn't reach collects under the two jambs.
    for _ in range(32):
        x, y = rng.uniform(.775, 1.29), rng.choice([-1, 1])*rng.uniform(.241, .298)
        z = level(x, y)
        size = rng.uniform(.0016, .0054)
        a0 = np.arange(5)*(2*pi/5)
        ring = size*np.c_[1.6*cos(a0), sin(a0), np.zeros(5)]*rng.uniform(.71, 1.14, (5, 1))
        g.skin([ring+[x, y, z-.001], ring*.57+[x, y, z+.61*size]],
               tint(JOINT, rng.uniform(.31, 1.41)), np.array([[.51], [1.]]))


def arch(angle, depth):
    return (.302+depth)*sin(angle), SPRING+(.188+depth)*cos(angle)


def vault(g):
    # Front and three staggered courses of firebrick, small radial joints.
    for row, (front, back) in enumerate(((.797, .944), (.948, 1.136),
                                         (1.14, 1.327), (1.331, 1.527))):
        count = (15, 11, 12, 11)[row]
        seams = np.linspace(-pi/2, pi/2, count+1)
        seams[1:-1] += g.r.uniform(-.025, .025, count-1)
        for a, b in zip(seams, seams[1:]):
            def bend_brick(x, arc, z, s):
                y, h = arch(arc/.31, z+.04*(row > 0))
                black = fade((h-1.525)*5.6)*fade((.445-abs(y))/.246)
                hot = fade((x-.78)/.46)
                return np.c_[x, y, h], s*(1-.88*black)*(.98-.74*hot)
            face = front+g.r.uniform(-.007, .005)
            mat = tint(FIRE if g.r.random() > .31 else CLINKER, g.r.uniform(.77, 1.19))
            block(g, (face, back, .31*a+.002, .31*b-.002, g.r.uniform(-.004, .003),
                      .125+g.r.uniform(-.009, .008)), mat, .006, (2, 3, 3) if not row else (2, 2, 2),
                  wear=1.34, warp=bend_brick)
        for side in (-1, 1):
            for i in range(3):
                z = DECK+.067*i
                y = (.363+.04*(row > 0))*side
                block(g, (front, back, y-.061, y+.061, z, z+.064),
                      tint(CLINKER, (.94-.23*row)*g.r.uniform(.76, 1.39)), .006, wear=1.15)
    # The back is sealed, not a lit rectangle or through path to the street.
    for i in range(6):
        z = DECK+.072*i
        seams = [-.426]+list(np.arange(-.302+.102*(i % 2), .36, .209))+[.43]
        for y, v in zip(seams, seams[1:]):
            block(g, (1.509, 1.571, y+.002, v-.002, z, z+.069),
                  tint(FIRE, g.r.uniform(.072, .186)*(1-.125*i)), .004)
    block(g, (1.546, 1.593, -.51, .49, 1.327, 1.845), tint(JOINT, .13))


def haunch(g):
    # Continuous render around the tunnel. A rounded, off-centre shoulder
    # runs into the return on the far side; the springers stay upright.
    u = np.r_[0., .012, np.linspace(.035, .71, 6), .727, .739]
    v = np.r_[np.linspace(-2.01, -pi/2, 7)[:-1], np.linspace(-pi/2, pi/2, 49),
              np.linspace(pi/2, 2.01, 7)[1:]]
    w = np.r_[0., .12, np.linspace(.205, .94, 10), .984, 1.]
    (i, j, k), t = boundary(len(u), len(v), len(w))
    a = np.clip(v[j], -pi/2, pi/2)
    drop = abs(v[j]-a)*.47
    inside_y, inside_z = arch(a, .033+.04*fade((u[i]-.10)*12))
    outer_y = .752*np.tanh(1.58*sin(a))/np.tanh(1.58)-.165
    outer_z = SPRING+.545*np.tanh(1.46*cos(a))/np.tanh(1.46)-.072*sin(a)
    outer_z += .072*sin(a)**5
    y = inside_y+(outer_y-inside_y)*w[k]
    z = inside_z+(outer_z-inside_z)*w[k]-drop
    x = .835+u[i]
    roundover = fade(1-u[i]/.035)*fade((w[k]-.94)/.06)
    x += .012*roundover+.018*w[k]**2+.009*cos(16*y+z)+.005*sin(21*z-6*y)
    y *= 1-.007*roundover
    z -= .006*roundover*fade((z-1.55)*7)
    p = np.c_[x, y, z]
    p += g.r.uniform(-.0014, .0014, p.shape)
    # A slipped patch, ochre splashes and a tongue of smoke, not a decal.
    smoke = exp(-((y+.035+.3*(z-1.82))/.255)**2-((z-1.78)/.19)**2)
    shade = (.926+.048*sin(35*y+9*z)+.045*sin(z*31+x*41))*g.r.uniform(.91, 1.06, len(x))
    shade *= 1-.84*smoke
    shade *= .23+.77*fade((w[k]-.055)*6)
    shade *= 1-.44*exp(-((z-1.336)/.066)**2)
    g.add(p, t, LIME, shade, .72)
    colors = g.parts[-1][2]
    for cy, cz, width in ((.454, 1.414, .036), (.518, 1.474, .026), (-.547, 1.68, .067),
                          (-.344, 1.87, .026), (.418, 1.626, .021), (.477, 1.531, .012)):
        spot = exp(-((y-cy)/width)**2-((z-cz)/(.77*width))**2)
        colors[:, :3] *= 1-spot[:, None]*[.26, .43, .54]
    # Sink a dark fissure in the actual render surface. Small slate-coloured
    # wedges straddle selected front edges; both ends key into the plaster.
    front = np.empty((len(v), len(w)), int)
    front[j[i == 0], k[i == 0]] = np.flatnonzero(i == 0)
    for n, line in ((22, [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
                    (40, [4, 5, 6, 7, 8, 9, 10]), (14, [5, 6, 7, 8, 9])):
        for m in line:
            n += g.r.choice([-1, 0, 0, 1])
            q = front[n, m]
            p[q, 0] += .004
            colors[q, :3] *= .64
    for seq in ([23, 24, 23, 23, 22, 23, 21, 21, 20, 20],
                [42, 42, 43, 42, 42, 41], [15, 14, 15, 15, 14]):
        path = [p[front[l, m]] for m, l in enumerate(seq, 3)]
        for a0, b0 in zip(path, path[1:]):
            if np.linalg.norm(a0-b0) < .01:
                continue
            split(g, a0, b0)


def split(g, a, b):
    delta = b-a
    along = np.cross(X, delta)
    along *= .0021/np.linalg.norm(along)
    q = np.array([-.0028*X, along+.004*X, -along+.004*X])
    rings = np.stack((a+q, b+q*.82))
    g.skin(rings, JOINT, [.55, .91, .86], soft=.15)


def return_flue(g):
    # Short closed lintel above a thick, locally patched lime return.
    for x, y, z, h, width, length, mat in (
            (1.14, -.504, 1.905, 2.17, .50, .56, ASH),
            (1.14, -.504, 2.131, 2.201, .462, .492, CLINKER),
            (1.142, -.506, 2.185, 2.902, .415, .442, LIME),
            (1.142, -.506, 2.886, 2.953, .452, .494, ASH),
            (1.142, -.506, 2.941, 3.094, .497, .549, JOINT)):
        stone(g, x-width/2, x+width/2, y-length/2, y+length/2, z, h, mat, .016)


def masonry(lib):
    g = Yard(32187)
    foundation(g)
    sill(g)
    vault(g)
    haunch(g)
    return_flue(g)
    for p, *_ in g.parts:
        p += ORIGIN
    g.emit(lib, 'SM_BreadOven')


def carved(k, p, t, finish, shade):
    # Split the grain at end cuts; keep the long faces in a shared chart.
    a, b, c = p[t].transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    axis = np.argmax(abs(n), axis=1)
    key = axis+3*(n[np.arange(len(n)), axis] < 0)
    group, ids = np.unique((t*6+key[:, None]).ravel(), return_inverse=True)
    idx, side = divmod(group, 6)
    uv = np.take_along_axis(p[idx]-p.min(0), (side[:, None]+[1, 2]) % 3, 1)
    uv[:, 0] *= np.where(side >= 3, -1, 1)
    k.add(p[idx], ids.reshape(-1, 3), finish, uv*[4.2, 1.65], shade[idx])


def shutter(k):
    # A seal let into the reveal, with the curved rebate sunk into the bricks.
    (i, j, m), t = boundary(2, 36, 2)
    angle = np.clip(j-1, 0, 33)*pi/33-pi/2
    y, z = arch(angle, .005+.024*m)
    z[(j == 0) | (j == 35)] = DECK
    carved(k, np.c_[.779+i*.034, y, z], t, IRON, .62+.53*m+.21*sin(29*y+12*z))
    pivot = np.array([.752, -.333, 0])
    # Fixed dogs, through pin, shouldered hinge and a small closing catch.
    for z in (1.384, 1.499):
        plank(k, (.797, -.352, z), (.096, .075, .029), IRON, .003)
        turned(k, pivot+z*Z, Z, [(-.019, .015), (.016, .015), (.019, .013)], RUST, 12)
    turned(k, pivot, Z, [(1.348, .012), (1.355, .012), (1.357, .008), (1.54, .008),
                        (1.541, .014), (1.553, .014), (1.56, .009)], IRON, 12)
    plank(k, (.789, .365, 1.456), (.066, .068, .083), IRON, .004)
    bend(k, [(.797, .367, 1.444), (.747, .367, 1.444), (.739, .367, 1.464),
             (.748, .367, 1.485)], .007, RUST, 8, 3)
    swung = len(k.parts)
    # The inward face is exposed as the door swings out. The soot thins at
    # the rim and at the rivets; the join at the foot is a later patch.
    u = np.linspace(-pi/2, pi/2, 36)
    (i, j, m), t = boundary(2, len(u), 15)
    y = .324*sin(u[j])
    z = 1.339+(.196+.213*cos(u[j]))*m/14
    x = .763+.015*i+.0011*sin(27*y+14*z)*sin(34*z)
    soot = fade((.29-abs(y))/.115)*fade((z-1.355)/.135)
    mottled = .14*sin(16*y+27*z)+.09*sin(96*y-64*z)
    start = len(k.parts)
    carved(k, np.c_[x, y, z], t, ('534337', .71, .35, .61), 1.05-.77*soot+mottled)
    stain(k, start, BLACK, lambda x, y, z: .83*fade((z-1.48)*6))
    for z in (1.424, 1.535):
        rod(k, pivot+(z-.017)*Z, pivot+(z+.017)*Z, .021, IRON, 12)
        plank(k, (.757, -.172, z), (.017, .335, .031), IRON, .003)
        plank(k, (.78, -.163, z), (.008, .26, .03), ('524e41', .63, .49, .69), .002)
        for y in (-.263, -.143, -.038):
            turned(k, (.779, y, z), X, [(0, .009), (.007, .0105), (.012, .006)], STEEL, 9)
    plank(k, (.776, 0., 1.346), (.005, .624, .021), BLACK, .0015)
    plank(k, (.78, .192, 1.373), (.006, .198, .042), IRON, .002)
    for y in (.11, .263):
        rod(k, (.778, y, 1.369), (.787, y, 1.369), .006, RUST, 9)
    # Lift the short dog from the keeper with the long end of the handle.
    # The worn wooden sleeve shows over the open leaf, clear of the masonry.
    axle = np.array([.737, .229, 1.461])
    turned(k, axle, X, [(-.019, .011), (-.014, .016), (.003, .016),
                        (.01, .022), (.043, .022), (.049, .016)], IRON, 14)
    lever = len(k.parts)
    plank(k, (.73, .229, 1.533), (.014, .026, .174), IRON, .003)
    bend(k, [(.73, .229, 1.597), (.724, .229, 1.627), (.702, .229, 1.65),
             (.685, .229, 1.676), (.684, .229, 1.707)], .009, IRON, 10, 4)
    turned(k, (.684, .229, 1.67), Z, [(0, .014), (.005, .019), (.012, .018), (.031, .014),
           (.09, .015), (.118, .02), (.126, .017), (.13, .011)], HONEY, 14)
    for z in (1.68, 1.787):
        band(k, (.684, .229, z), Z, .020, .003, .008, IRON, 12)
    k.turn(axle, (-9, 0, 0), lever)
    k.turn(pivot, (0, 0, 165), swung)
    # Driven cramps bridge the old split on the far shoulder.
    for y, z in ((-.531, 1.746), (-.583, 1.806)):
        bend(k, [(.873, y-.053, z), (.837, y-.053, z), (.818, y-.033, z),
                 (.817, y+.03, z+.013), (.837, y+.053, z+.014),
                 (.875, y+.053, z+.014)], .0055, IRON, 8, 4)


def bench(k):
    # Paired trestles and a low stretcher, pinned through the near apron.
    start = len(k.parts)
    for y in (.738, 1.333):
        for x in (.683, 1.274):
            plank(k, (x, y, .747), (.082, .086, .854), OAK, .006)
            plank(k, (x, y, .377), (.085, .092, .042), DARK, .004)
        for z in (.509, 1.099):
            plank(k, (.974, y, z), (.624, .049, .077), OAK)
            rod(k, (.638, y, z), (.66, y, z), .012, HONEY)
    for x in (.69, 1.268):
        plank(k, (x, 1.034, 1.122), (.05, .601, .107), DARK, .005)
    plank(k, (.97, 1.033, .529), (.067, .706, .059), OAK)
    # Deck boards are flush. Keep one board clear of the peel by the end.
    for i, x in enumerate((.71, .885, 1.06, 1.235)):
        plank(k, (x, 1.032, 1.198), (.174, .82, .052), (OAK, DARK, OAK, OAK)[i], .004)
    stain(k, start, DARK, lambda x, y, z: fade((.55-z)*5))
    for x in (.656, .704):
        for y in (.738, 1.333):
            rod(k, (x, y, 1.219), (x, y, 1.2241), .006, DARK, 8)


def landing(k):
    # Single broad elm tray with the west end rounded over by sleeves.
    u = np.r_[.552, .556, np.linspace(.562, 1.089, 21), 1.095, 1.098]
    v = np.r_[.673, .676, np.linspace(.682, 1.246, 30), 1.251, 1.255]
    (i, j, m), t = boundary(len(u), len(v), 4)
    x, y, z = u[i], v[j], np.array([1.224, 1.23, 1.254, 1.26])[m]
    dx, dy = np.clip(x, .563, 1.086), np.clip(y, .685, 1.243)
    r = np.hypot(x-dx, y-dy)
    xy = fade((r-.011)/.006)
    x -= xy*(x-dx)*.14
    y -= xy*(y-dy)*.14
    z -= np.sign(z-1.24)*fade((r-.005)/.006)*.004
    grain = sin(166*x+.74*cos(9*y)+.59*sin(27*x+4*y))
    rub = exp(-((x-.74)/.165)**2-((y-.969)/.21)**2)
    start = len(k.parts)
    carved(k, np.c_[x, y, z], t, ('815435', .68, 0., .64), .76+.19*rub+.12*grain+.07*sin(333*x-8*y))
    stain(k, start, FLOUR, lambda x, y, z: fade((z-1.246)*71)*(
          .32*exp(-((x-.848)/.171)**2-((y-.979)/.169)**2)+.04*sin(63*x+49*y)+.023*cos(99*y)
          +.22*exp(-((x-.865)/.052)**2-((y-.824-.18*(x-.85))/.025)**2)))
    for y in (.671, 1.256):
        plank(k, (.807, y, 1.242), (.353, .013, .022), DARK, .005)
        for x in (.657, .952):
            rod(k, (x, y-.008, 1.242), (x, y+.008, 1.242), .0045, STEEL, 9)
    # A handful of crust flakes beyond the hand's sweep, clustered rather
    # than distributed throughout the working area.
    rng = np.random.default_rng(815)
    for i in range(13):
        x = rng.uniform(1.014, 1.063)
        y = (.789 if i < 9 else 1.112)+rng.uniform(-.041, .05)
        r = rng.uniform(.0019, .0041)
        turned(k, (x, y, 1.26), Z, [(0, r*.8), (.66*r, r), (1.23*r, .42*r)],
               (ELM, FLOUR, HONEY)[i % 3], 5)
        for p, *_ in k.parts[-3:]:
            p[:, 0] += .28*(p[:, 1]-y)+.17*(p[:, 2]-1.26)
            p[:, 1] = y+1.59*(p[:, 1]-y)


def scraper(k):
    # The scraper rests blade-down on the table, just behind the tray.
    start = len(k.parts)
    plank(k, (1.202, .819, 1.2255), (.131, .106, .003), ('b6b5a2', .43, .56, .49), .0007)
    plank(k, (1.202, .843, 1.229), (.129, .017, .007), IRON, .002)
    turned(k, (1.131, .861, 1.24), X, [(0, .011), (.005, .016), (.021, .016),
           (.111, .014), (.141, .016), (.147, .012)], DARK, 14)
    for x in (1.149, 1.25):
        rod(k, (x, .86, 1.224), (x, .86, 1.257), .0036, STEEL)
    k.turn(np.array([1.202, .819, 1.224]), (0, 0, -51), start)
    # A low flour crock. Thrown foot, pinched lip and a shallow dusting.
    at = (1.217, 1.162, 1.224)
    turned(k, at, Z, [(0, .056), (.007, .057), (.012, .065), (.043, .085),
           (.076, .092), (.083, .097), (.09, .096), (.092, .089),
           (.08, .084), (.04, .076), (.013, .055)], ('98502f', .63, 0., .54), 28)
    band(k, (1.217, 1.162, 1.299), Z, .093, .003, .005, ('d6b77e', .48, 0., .35), 28)
    turned(k, at, Z, [(.039, .077), (.049, .079), (.057, .044), (.058, .017)], FLOUR, 24)


def peel(k):
    # Park the blade upwards. The shaft seats against the end of the bench;
    # a widening socket laps the tapered blade of the thin shovel.
    origin = np.array([1.195, 1.524, .32])
    start = len(k.parts)
    turned(k, origin, Z, [(0, .012), (.006, .016), (.047, .017), (.068, .014),
           (.32, .014), (.73, .015), (1.15, .017), (1.265, .017), (1.325, .02),
           (1.415, .023), (1.506, .014)], ELM, 16)
    for z in (1.266, 1.282):
        band(k, origin+Z*z, Z, .0195, .004, .011, IRON, 16)
    widths = [.024, .044, .079, .097, .112, .119, .122, .123, .122, .12, .116, .106, .082, .037]
    heights = [1.32, 1.346, 1.368, 1.391, 1.423, 1.47, 1.53, 1.60, 1.663, 1.713, 1.743, 1.77, 1.792, 1.801]
    (i, j, m), t = boundary(2, 19, len(widths))
    y = (j/9-1)*np.array(widths)[m]
    z = np.array(heights)[m]
    x = (2*i-1)*(.012-.004*abs(y/.12)**2-.005*fade((z-1.64)/.16))
    x += .007+.0012*sin(z*12+16*y)
    light = .92+.12*sin(208*y+2.7*z)+.08*cos(94*y+11*z)-.37*fade((z-1.733)/.067)
    carved(k, np.c_[x, y, z]+origin, t, ELM, light)
    stain(k, start, DARK, lambda x, y, z: fade((z-2.016)*8)+.53*exp(-((z-.68)/.19)**2))
    stain(k, start, FLOUR, lambda x, y, z: .51*exp(-((z-1.917)/.139)**2-((y-1.55)/.09)**2))
    for z in (1.72, 1.788):
        rod(k, (1.171, 1.524, z), (1.218, 1.524, z), .0055, IRON, 10)
    k.turn(origin, (0, 4.5, -90), start)
    k.turn(origin, (0, -5.4, 0), start)
    floor = min(p[:, 2].min() for p, *_ in k.parts[start:])
    for p, *_ in k.parts[start:]:
        p += [.076, 0, .32-floor]
    # Open fork, not a closed loop through which the peel couldn't be lifted.
    for x in (1.158, 1.221):
        plank(k, (x, 1.439, 1.199), (.034, .025, .049), IRON, .004)
        turned(k, (x, 1.434, 1.204), (0, 1, .22), [(0, .009), (.043, .008),
               (.048, .012), (.055, .011), (.061, .005)], ('785036', .65, .31, .62), 10)


def build(lib):
    masonry(lib)
    k = Kit()
    shutter(k)
    bench(k)
    landing(k)
    scraper(k)
    peel(k)
    for p, *_ in k.parts:
        p += ORIGIN
    k.write(lib, 'SM_OvenStock')
    bake(lib)


if __name__ == '__main__':
    assets = Assets(sys.argv[1])
    build(assets)
    assets.commit()
