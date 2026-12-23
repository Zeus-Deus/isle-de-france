"""A patch-silvered daylight lamp. Sill centre, +Y out, +Z up.

Dimensions in the workshop below are mm; the two Kits and the source witness
are local metres. The street and stair share the same detachable shoe.
"""
from pathlib import Path
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, mesh
from hardware import Kit, basis, srgb

FRONT_EXIT = (-.021, .046, .245)
FRONT_NORMAL = (0., 1., 0.)


def finish(hexcode, rough, metal, grain):
    return np.r_[srgb(hexcode), rough, metal, grain]


# Iron slip, ash glaze and unglazed breaks. Keep the last channel below
# SurveyMetal's cloth transition, including the soot in the shade folds.
IRON = finish('414b4a', .57, .54, .52)
COLD = finish('314042', .64, .35, .63)
SEAL = finish('242a29', .73, .04, .40)
HIGH = finish('98958a', .35, .75, .24)
TIN = finish('c2c1b6', .26, .86, .14)
CLAY = finish('b07350', .75, .01, .57)
ASH = finish('c5b999', .46, .01, .32)
GLAZE = finish('73968b', .36, .02, .25)
RUST = finish('744a38', .71, .15, .66)


def blend(a, b, weight):
    return a+(b-a)*np.asarray(weight)[..., None]


def add(kit, points, faces, paint, uv):
    coat = np.broadcast_to(paint, (*points.shape[:-1], 6)).reshape(-1, 6)
    assert np.all((coat >= 0) & (coat <= 1)), 'finish outside linear export range'
    kit.add(points*.001, faces, (coat[:, :4], coat[:, 4:]), uv)


def band(kit, rings, paint, creases=(), corners=(), end_strip=False):
    """Sweep cyclic sections, splitting the UV seam and only the named folds.
    Rings run CCW viewed from the finishing end; end disks get planar charts.
    """
    p = np.asarray(rings)
    h, n, _ = p.shape
    c = np.broadcast_to(paint, (h, n, 6))
    side = np.r_[np.arange(n), 0]
    r = p[:, side]
    a = np.linalg.norm(np.diff(r, axis=1), axis=2).mean(0)
    b = np.linalg.norm(np.diff(r, axis=0), axis=2).mean(1)
    uv = np.stack(np.meshgrid(np.r_[0, a.cumsum()], np.r_[0, b.cumsum()]), -1)*.01
    for rows in np.split(np.arange(h-1), creases):
        i = slice(rows[0], rows[-1]+2)
        for cols in np.split(np.arange(n), corners):
            j = slice(cols[0], cols[-1]+2)
            q = r[i, j]
            add(kit, q, mesh.grid(*q.shape[:2])[:, [0, 2, 1]], c[i][:, side[j]], uv[i, j])
    for k in (0, -1):
        if end_strip:
            q, coat = p[k], c[k]
            a = np.arange(n//2-1)
            t = np.vstack((np.c_[a, a+1, n-1-a], np.c_[a+1, n-2-a, n-1-a], [n//2-1, n//2, n//2+1]))
            chart = q[:, 1:]*.01
        else:
            q = np.vstack((p[k], p[k].mean(0)))
            edge = q[:-1]-q[-1]
            plane = np.cross(edge, np.roll(edge, -1, 0)).sum(0)
            chart = (q-q[-1]) @ basis(plane)[:2].T*.01
            t = np.column_stack((side[:-1], side[1:], np.full(n, n)))
            coat = np.vstack((c[k], c[k].mean(0)))
        add(kit, q, t if k else t[:, [0, 2, 1]], coat, chart)


def pot(kit, sections, n=24, beaten=False):
    """Turn an oval with a moving centre. A shallow finger dent in the slip
    and a few missing flakes expose the fired body, not a row of painted dots.
    """
    theta = np.arange(n)*2*np.pi/n
    rings, paints = [], []
    for x, y, z, a, b, coat in sections:
        damage = np.exp(-((theta-1.08)*4)**2-((z-77)/12)**2) if beaten else 0.
        dent = 1-.073*damage
        if beaten:
            dent += .016*np.cos(7*theta+.055*z)+.011*np.sin(3*theta-.12*z)
        rings.append(np.column_stack((x+a*dent*np.cos(theta), y+b*dent*np.sin(theta), np.full(n, z))))
        paints.append(blend(coat, CLAY, damage))
    band(kit, rings, np.array(paints).reshape(len(rings), -1, 6), range(1, len(rings)-1))


def pin(kit, x, y, z, radius, length=5, coat=HIGH, side=1):
    angle = np.arange(10)*np.pi/5
    rings = []
    for d, r in [(-length, .78), (-.8, 1), (.4, .94), (1.3, .64)]:
        rings.append(np.column_stack((x+r*radius*np.cos(angle), np.full(10, y+d*side), z-r*radius*side*np.sin(angle))))
    band(kit, rings, np.array([IRON, IRON, coat, coat])[:, None], (1, 2))


def bow(kit, path, paint, n=10):
    # Flat-sided bail rolled round the path in the XZ plane, thickness in Y.
    a = np.arange(n)*2*np.pi/n
    p = np.array(path)
    dx, dz = np.gradient(p[:, [0, 2]], axis=0).T
    norm = np.hypot(dx, dz)
    radial = np.column_stack((dz/norm, np.zeros(len(dx)), -dx/norm))
    q = (p[:, None, :3]+radial[:, None, :]*(p[:, 3:4]*np.cos(a))[:, :, None]
         +np.array([0, 1, 0])*(p[:, 4:5]*np.sin(a))[:, :, None])
    band(kit, q, np.array(paint)[:, None])


def pan(u, v):
    # A raising block with one high shoulder. The courses lift slightly
    # at their outer ends; positive depth is towards the passing carrier.
    x = 145*u*(1+.14*v)+23*v+4+5*u*u+24*np.minimum(u, 0)**2
    z = 245+146*v+u*(15+18*v)+10*u*u*(1-v*v)
    return np.stack((x, -31+40*(u*u+v*v)+2*u*v+2*u, z), -1)


def shell(kit):
    a = np.arange(64)*np.pi/32
    r = np.linspace(.10, .96, 9)
    profile = [(k, 0, COLD) for k in r]+[
        (.965, 4, IRON), (.981, 6, HIGH), (1.008, 6.5, IRON), (1.033, 3.5, COLD),
        (1.038, -3, IRON), (1.026, -7, COLD), (1., -9, COLD)]+[(k, -8, COLD) for k in r[::-1]]
    rings, paint = [], []
    for k, height, colour in profile:
        q = pan(k*np.cos(a), k*np.sin(a))
        q[:, 1] += height+k**4*(.8*np.sin(5*a)+.45*np.cos(11*a))
        scar = np.exp(-((a-4.12)*5)**2)+.55*np.exp(-((a-5.7)*6)**2)
        rings.append(q)
        paint.append(blend(colour, RUST, scar*k**3*.83))
    band(kit, rings, paint, (8, 10, 12, 15, 16))


def backstay(kit):
    # Riveted straps follow the back, flaring under the outer peens.
    # They take the thrust of the hood down to the two unequal heel lugs.
    for sign, start, end in [(-1, -.21, -.66), (1, .57, .41)]:
        s = np.linspace(0., 1., 15)
        u = start+(end-start)*s+sign*.095*np.sin(np.pi*s)
        v = (1-s)*(-.93 if sign < 0 else -.76)+s*(.68 if sign < 0 else .86)
        p = pan(u, v)
        p[:, 1] -= 9
        w = 6+5*abs(2*s-1)**5
        bow(kit, np.column_stack((p, w, np.full(len(p), 3.8))),
            blend(IRON, HIGH, .31+.23*np.sin(7*s)), 12)
        for i in [0, 7, 14]:
            x, y, z = p[i]
            pin(kit, x, y-4.8, z, 5 if i != 7 else 3.8, 9, HIGH, -1)


def patch(kit, quad, colour, rng):
    # Clip each corner independently. A thin burnished bevel around a
    # lightly pitched face, with a much darker bed going into the pan.
    q = np.array(quad)
    p = np.empty((8, 2))
    for i, step in enumerate((1, -1)):
        p[i::2] = q+(np.roll(q, step, axis=0)-q)*rng.uniform(.033, .089, (4, 1))
    base = pan(*p.T)
    pitch = (p-p.mean(0)) @ rng.uniform(-6, 6, 2)
    lip = base.copy()
    lip[:, 1] += 3.6+pitch+rng.uniform(-.45, .45)
    face = lip+.046*(lip.mean(0)-lip)+[0, .85, 0]
    stain = np.minimum(.66, rng.random(8)**9*.48+.035*(1-p[:, 1]))
    colour = blend(colour, IRON, stain)
    paint = np.stack((colour, blend(colour, HIGH, .67), np.broadcast_to(SEAL, (8, 6))))
    band(kit, [face, lip, base-[0, 3.4, 0]], paint, (1,), corners=range(1, 8))


def silver(kit):
    rng = np.random.default_rng(7441)
    levels = [-.923, -.81, -.655, -.485, -.30, -.10, .09, .29, .472, .65, .807, .922]
    clean = finish('dcdace', .17, .95, .08)
    dulled = finish('a1b0b4', .26, .88, .18)
    for row, count in enumerate([4, 7, 8, 9, 10, 11, 10, 9, 8, 7, 4]):
        a, b = levels[row]+.0055, levels[row+1]-.0055
        # A dropped half joint on alternate courses. Keep both ends within
        # the rolled margin, including along the steepest parts of the bowl.
        bounds = np.linspace(-1, 1, count+1)
        bounds[1:-1] += rng.uniform(-.024, .024, count-1)

        def point(x, v):
            edge = np.sqrt(.95**2-v*v)
            mean = np.sqrt(.95**2-((a+b)*.5)**2)
            width = mean+(edge-mean)*abs(x)**2
            return np.array([x*width, v])

        for col, (l, r) in enumerate(zip(bounds, bounds[1:])):
            l, r = l+.005, r-.005
            A, B, C, D = point(l, a), point(r, a), point(r, b), point(l, b)
            shade = blend(dulled, clean, rng.random())
            if (row, col) == (4, 8):
                # A miscut replacement: two unequal pieces stitched across
                # the diagonal. The lower piece is newer than its neighbour.
                E, F = A+.32*(B-A), D+.67*(C-D)
                patch(kit, [A, E-[.009, 0], F-[.009, 0], D], TIN, rng)
                patch(kit, [E+[.009, 0], B, C, F+[.009, 0]], blend(shade, IRON, .47), rng)
                for t in (.26, .73):
                    centre = E+t*(F-E)
                    q = pan(*(centre+np.array([[-.05, 0], [.05, 0]])).T)
                    q[:, 1] += 6.5
                    for x, y, z in q:
                        pin(kit, x, y, z, 2.45, 10, RUST)
                    bow(kit, [(*v, 1.25, 1.1) for v in q], [RUST, HIGH], 8)
            else:
                patch(kit, [A, B, C, D], shade, rng)


def crown(x):
    u = (x-2)/97
    return 414-39*u*u+29*u


def shade(kit):
    # A folded drip hood. Corrugations die away into the back flange;
    # the return at the very front stays dark beneath its polished roll.
    u = np.linspace(-1, 1, 71)
    flute = (1+np.cos(14*np.pi*u))*.5
    ribs = 5.2*flute-.8*np.sin(7*u)
    hood, coats = [], []
    for y, h, k, colour in [(-18, -25, 0, COLD), (-15, -12, .15, COLD), (-4, -2, .5, IRON),
                            (13, 0, .9, IRON), (32, -4, 1, IRON), (43, -9, .88, IRON),
                            (46, -14, .48, HIGH), (45, -19, .12, IRON), (41, -19, .10, SEAL),
                            (39, -13, .57, COLD), (30, -9, .9, COLD), (12, -6, .76, SEAL),
                            (-3, -8, .33, SEAL), (-11, -16, 0, COLD), (-13, -27, 0, COLD)]:
        x = 2+97*u
        hood.append(np.column_stack((x, y-14*u*u, crown(x)+h+k*ribs)))
        coats.append(blend(colour, SEAL, .67*(1-flute)*k))
    # Sections are clockwise in YZ: sweep in the -X direction.
    p = np.stack(hood, 1)[::-1]
    c = np.stack(coats, 1)[::-1]
    # Keep both thin arched end strips closed without spanning the hollow.
    band(kit, p, c, corners=(5, 6, 7, 8, 9, 14), end_strip=True)
    # Unequal wrap-over cheeks. The outer halves turn forward to catch the
    # drip edge; the through pins seat in the rolled rim, not in the silver.
    for x, z, dx in [(-85, 324, -3), (90, 389, 1)]:
        top = crown(x+dx)
        bow(kit, [(x, 12, z-10, 7, 6), (x, 16, z, 12, 9), (x+dx, 16, z+9, 9, 9),
                  (x+dx, 14, top-6, 6, 6)], [IRON, COLD, IRON, HIGH], 14)
        bow(kit, [(x, 21, z-12, 6, 4), (x, 24, z-5, 10, 4),
                  (x, 27, (z+top-20)*.5, 9, 4), (x, 28, top-17, 7, 3.5),
                  (x, 27, top-14, 5, 3)], [COLD, IRON, IRON, HIGH, IRON], 14)
        pin(kit, x, 30, z-6, 6.6, 29, IRON)
        pin(kit, x, 32, z-6, 3.9, 7, HIGH)


def shoe(kit):
    pot(kit, [(0, 0, 0, 99, 41, SEAL), (0, 0, 3, 104, 45, IRON),
              (0, 0, 11, 104, 45, COLD), (0, 0, 14, 99, 42, HIGH),
              (0, 0, 16, 94, 40, IRON)], 32)
    pot(kit, [(0, 0, 14, 82, 35, SEAL), (0, 0, 19, 82, 35, SEAL),
              (0, 0, 21, 88, 38, HIGH), (0, 0, 27, 86, 37, IRON),
              (-4, 0, 34, 69, 32, COLD)], 28)
    # The long crook braces the rear shell; the shorter one carries the weight
    # behind the throat. A window is left through to the stone between them.
    bow(kit, [(27, -6, 28, 17, 15), (42, -7, 41, 12, 13), (61, -8, 53, 9, 12),
              (75, -7, 72, 8, 11), (78, -6, 90, 8, 10), (77, -4, 108, 9, 10),
              (71, -2, 122, 12, 11), (60, 0, 137, 16, 10)], [COLD, IRON, IRON, HIGH, IRON, IRON, COLD, IRON], 14)
    pin(kit, 61, 17, 136, 8.6, 24, IRON)
    pin(kit, 61, 19, 136, 4.6, 6)
    bow(kit, [(-42, -6, 28, 13, 13), (-50, -9, 48, 10, 11), (-52, -10, 72, 9, 10),
              (-45, -8, 92, 12, 12), (-35, -5, 116, 19, 13)], [IRON, COLD, COLD, IRON, IRON])
    # Cam across the joint of sole and shoe. The end of the lever is a
    # flattened spoon; only the high spot under the thumb is bright.
    pin(kit, 26, 40, 16, 11, 15, IRON)
    pin(kit, 26, 42, 16, 8, 16)
    pin(kit, 46, 37, 24, 6.5, 14, COLD)
    bow(kit, [(23, 41, 16, 5, 3), (33, 41, 19, 4, 3), (46, 41, 24, 4, 2.9),
              (57, 41, 28, 7, 3), (63, 42, 30, 9, 3.5), (71, 44, 32, 10, 4),
              (79, 45, 34, 8, 3), (84, 45, 35, 4, 2)], [IRON, IRON, IRON, IRON, HIGH, TIN, HIGH, IRON], 14)
    pin(kit, 26, 44, 16, 3.5, 5, IRON)


def socket(kit):
    pot(kit, [(-15, 4, 30, 43, 23, RUST), (-15, 5, 36, 48, 25, CLAY),
              (-16, 7, 43, 48, 26, ASH), (-17, 9, 48, 42, 24, GLAZE),
              (-18, 12, 55, 33, 21, GLAZE), (-19, 14, 66, 27, 19, ASH),
              (-21, 15, 79, 26, 19, ASH), (-22, 16, 90, 31, 21, ASH),
              (-22, 17, 96, 39, 23, GLAZE), (-22, 17, 100, 46, 24, GLAZE),
              (-21, 17, 108, 49, 25, ASH), (-21, 17, 113, 48, 25, CLAY)], 28, True)
    pot(kit, [(-21, 17, 111, 49, 25, IRON), (-21, 17, 115, 52, 27, IRON),
              (-21, 17, 121, 51, 26, HIGH), (-21, 17, 123, 47, 24, COLD),
              (-21, 18, 129, 42, 22, COLD), (-21, 18, 133, 41, 22, IRON)], 28)
    pot(kit, [(-21, 23, 129, 26, 16, IRON), (-21, 23, 135, 27, 17, SEAL),
              (-21, 23, 136, 28, 18, HIGH), (-21, 23, 138, 28, 18, HIGH),
              (-21, 23, 140, 25, 16, SEAL)])
    pot(kit, [(-21, 23, 350, 24, 16, SEAL), (-21, 23, 352, 26, 17, HIGH),
              (-21, 23, 354, 26, 17, HIGH), (-21, 23, 356, 26, 17, SEAL),
              (-21, 22, 359, 42, 21, IRON), (-21, 22, 365, 44, 22, HIGH),
              (-21, 22, 372, 40, 21, COLD), (-21, 20, 376, 30, 18, IRON),
              (-18, 19, 381, 24, 16, COLD), (-18, 19, 385, 22, 15, HIGH)])
    # Scribe the top of the clip to the asymmetric underside of the shade.
    a = np.arange(18)*np.pi/9
    x, y = -16+14*np.cos(a), 16+10*np.sin(a)
    band(kit, [np.column_stack((x, y, np.full(18, 382))),
               np.column_stack((x, y, crown(x)-4.5))], np.array([SEAL, IRON])[:, None])
    for sign in (-1, 1):
        x = -21+sign*35
        for z, direction in [(133, 1), (358, -1)]:
            y = 16 if direction > 0 else 21
            ferrule = [(x, y, z+direction*h, r, r, coat) for h, r, coat in [
                (-7, 8, IRON), (-1, 9, COLD), (1, 9, HIGH), (3, 8, IRON), (6, 7, IRON)]]
            pot(kit, ferrule[::direction], 12)
        path = [(-21+sign*d, y, z, r, r*.82) for d, y, z, r in [
            (35, 16, 131, 5.7), (35, 16, 142, 5.4), (38, 14, 154, 4.6),
            (41+sign, 12, 200, 4.1), (41, 12, 261, 4), (38, 13, 316, 4.4),
            (35, 20, 348, 5), (35, 21, 360, 5.6)]]
        bow(kit, path, [IRON, GLAZE, ASH, ASH, ASH, ASH, GLAZE, IRON])


def blade(kit):
    # Double-convex cross section with a milk-white heart. Ease the value at
    # the closed ends and through the thickness rather than baking in bloom.
    a = np.arange(28)*np.pi/14-np.pi/2
    rings, paint = [], []
    edge = finish('9a987e', .32, 0, .11)
    milk = finish('fff5d9', .21, 0, .035)
    for z, w, strength in [(134, .69, .08), (143, .81, .46), (155, .92, .84),
                            (181, .98, .97), (221, 1, 1), (245, 1, 1), (275, .99, 1),
                            (323, .93, .93), (341, .85, .78), (349, .76, .43), (356, .66, .08)]:
        rings.append(np.column_stack((-21+24*w*np.cos(a), 23+17*w*np.sin(a), np.full(len(a), z))))
        paint.append(blend(edge, milk, strength*(.55+.45*np.sin(a))))
    band(kit, rings, paint)


def build(lib):
    body, glass = Kit(), Kit()
    shell(body)
    backstay(body)
    silver(body)
    shade(body)
    shoe(body)
    socket(body)
    blade(glass)
    body.write(lib, 'SM_GatherLight')
    glass.write(lib, 'SM_GatherLens', 'M_GatherLens')


if __name__ == '__main__':
    library = Assets(Path(sys.argv[1]))
    build(library)
    library.commit()
