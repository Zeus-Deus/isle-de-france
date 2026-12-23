"""The cutter leaves one broad, ragged tongue and a furrow in the pith.
The pale side curls in on itself. This is laid out to breathe, not heaped.
"""
import numpy as np
from assets import mesh
from hearth_stock import X, Y, Z, face, plank, rod, turned, bend, band


REED = ('bc874c', .65, 0., .54)
WILLOW = ('90532a', .57, 0., .51)
THREAD = ('38786d', .68, 0., .88)
BONE = ('e5c494', .44, 0., .29)
HORN = ('b97737', .42, .24, .45)


def ribbon(k, path, wide, out, half, skin, rind, dry=False, press=False):
    """Sweep a folded section. wide cross out follows the cut. Separate
    the two colours along the torn edge, never lay one skin atop another.
    """
    cream = ('e5ab64' if dry else 'efd592', .72, 0., .51)
    t = np.linspace(0, 1, len(path))
    lip = np.stack([path+wide*(half*u)[:, None]+out*(rind*v)
                    for u, v in ((-.98, .36), (-1, -.53), (.04, -.92),
                                 (1, -.49), (.96, .39), (.04, .08))], axis=1)
    if press:
        # Turn down the two outer ridges around the low point. Compress
        # the crease here too, without flattening the inner pith into it.
        z = lip[:, :, 2].min()
        i = lip[:, :, 2].min(1).argmin()
        footprint = lip[max(0, i-1):i+2, :, 2]
        footprint[:, [0, 4, 5]] = z
        footprint[:, 1:4] = z+[.004, .006, .004]
    uv = np.stack(np.meshgrid([0., .23], t*3.1), axis=-1)
    tone = .96+.098*np.sin(47*t)+.059*np.cos(86*t)-.35*np.exp(-((t-.97)*23)**2)
    for i, j in enumerate((1, 2, 3, 4, 5, 0)):
        f = lip[:, [i, j]]
        c = skin if i in (0, 3, 4, 5) else cream
        edge = [.77, 1.11] if i in (3, 5) else [1., .83]
        k.add(f, mesh.grid(len(t), 2)[:, ::-1], c, uv, tone[:, None]*edge)
        # A bruised edge and darker pores around the knife's entry.
        rgba = k.parts[-1][-1].reshape(len(t), 2, 4)
        scar = np.exp(-((t-.08)*14)**2)+.5*np.exp(-((t-.76)*29)**2)
        if i in (0, 3, 4, 5):
            fleck = np.maximum(0., np.sin(77*t+i)+np.cos(19*t)-1.2)
            rgba[:, 0, :3] *= 1.-(scar+fleck)[:, None]*[.24, .45, .39]
            rgba[:, :, 3] += .11*scar[:, None]
    # The crease makes the section concave; fan from the bottom of its V.
    for i, order in ((0, [5, 4, 3, 2, 1, 0]), (-1, [5, 0, 1, 2, 3, 4])):
        cap = lip[i, order]
        face(k, cap, cream, (cap-path[i]) @ np.stack((wide[i], out[i]), 1)*7, .9)


def scroll(k, rng, at, size, dry=False):
    phase = rng.uniform(-.35, .63)
    turns = rng.uniform(.86, 1.53) if dry else rng.uniform(1.02, 2.04)
    t = np.linspace(0., 1., 48 if dry else 64)
    a = phase-2.42+t*turns*2*np.pi
    r = size*(1.-.65*t)*(.93+.042*np.cos(a*3+phase)+.025*np.sin(7*a))
    normal = np.column_stack((0*t, np.cos(a), np.sin(a)))
    path = r[:, None]*normal
    path[:, 0] = .004*np.sin(1.6*a)+.006*(t-.5)
    path[:, 2] *= rng.uniform(.67, 1.31)
    roll = (.26*np.cos(3*a)+.65*np.exp(-((t-.39)*18)**2))[:, None]
    roll *= np.minimum(1, np.abs(a[:, None]+np.pi/2))
    if dry:
        roll *= .52
    wide = np.cos(roll)*X+np.sin(roll)*normal
    out = np.cos(roll)*normal-np.sin(roll)*X
    half = rng.uniform(.012, .018)*(.90+.10*np.sin(2*a)+.047*np.cos(33*a))
    half *= .58+.42*np.sin(t*np.pi)**.32
    fresh = ['d57c1c', 'e9a629', 'f2b849', 'e49329', 'ddb63c', 'ce671b']
    sun = ['a54e23', 'bd6829', 'd78833', 'bf732b']
    skin = (rng.choice(sun if dry else fresh), .64 if dry else .44, 0., .45)
    start = len(k.parts)
    ribbon(k, path, wide, out, half, skin, .0037 if dry else .0054, dry, press=True)
    k.turn(np.zeros(3), (0, 0, rng.uniform(-11., 11.)), start)
    # Bed the low point on a split cane rather than bridging a hole.
    p = np.vstack([v for v, *_ in k.parts[start:]])
    foot = p[p[:, 2] == p[:, 2].min()].mean(0)
    center = np.array(at)-foot*Z
    if not dry:
        x = center[0]+foot[0]
        center[0] += .03*round(x/.03)-x
    for p, *_ in k.parts[start:]:
        p += center


def batch(k):
    rng = np.random.default_rng(411)
    # The last row has been started. A small end came off the same knife.
    for i, x in enumerate((.121, .061, 0., -.061, -.122)):
        for j, y in enumerate((-.192, -.064, .064, .192)):
            if (i, j) in ((4, 1), (4, 2), (3, 3), (1, 0), (2, 2)):
                continue
            size = .041 if (i, j) in ((0, 0), (2, 3)) else rng.uniform(.045, .064)
            scroll(k, rng, (x, y+rng.uniform(-.005, .005), 0.), size)


def clip(k, y):
    # Forked ivory leaf over the draw rail; a worn bronze hinge pins each leaf.
    for side in (-1, 1):
        w = y+side*.017
        bend(k, [(.161, w, .023), (.162, w, .038), (.168, w, .052),
                 (.183, w, .061), (.198, w, .058), (.208, w, .047),
                 (.212, w, .032), (.214, w, .016), (.220, w, .003)], .0085, BONE, 10, 3)
    rod(k, (.21, y-.030, .034), (.21, y+.030, .034), .006, HORN, 12)
    plank(k, (.198, y, .031), (.029, .023, .017), HORN, .003)
    rod(k, (.194, y, .032), (.268, y, .032), .011, HORN, 12)
    turned(k, (.265, y, .032), X, [(-.009, .014), (.002, .018), (.011, .018),
                                    (.015, .014), (.016, .009)], BONE, 16)


def basket(k):
    # The broad canes carry the fruit. The thin cross laths are underneath.
    for s in (-1, 1):
        plank(k, (0, s*.283, -.020), (.388, .037, .018), WILLOW, .003)
        plank(k, (0, s*.292, .012), (.39, .027, .054), REED, .004)
        plank(k, (s*.181, 0, .013), (.029, .586, .055), WILLOW, .004)
        rod(k, (s*.182, -.301, .041), (s*.182, .301, .041), .006, REED, 10)
        for x in (-.181, .181):
            for i in range(3):
                band(k, (x, s*(.225+i*.012), .041), Y, .008, .003, .007, THREAD, 10)
        clip(k, s*.149)
    plank(k, (.197, 0, .015), (.008, .598, .031), THREAD, .002)
    for i in range(-5, 6):
        plank(k, (.030*i, 0, -.0065), (.023, .576, .013), REED if i % 4 else WILLOW, .002)
    for j in range(-8, 9):
        plank(k, (0, j*.031, -.015), (.352, .010, .007), WILLOW if j % 3 else REED, .001)
    turned(k, (.265, 0, .032), Y, [(-.168, .009), (-.145, .013), (-.115, .014),
                                    (-.063, .011), (.061, .011), (.108, .014),
                                    (.146, .013), (.169, .009)], WILLOW, 16)
    for i in range(-6, 7):
        band(k, (.265, i*.013, .032), Y, .014, .005, .011, THREAD if abs(i) < 5 else REED, 12)
