"""Detachable launch cylinder. Hull-local metres, +X bow, +Y starboard.

Use Rack instead of Fit. Bottle shares the hull datum so the donor's
positions, tangents, finish and normals survive a lossless split. To turn
it around the tank axis use an intermediate parent at CENTRE. Reg swings
about its first-stage swivel and Mask pivots on the midpoint of the eyes.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from assets import Assets, block, mesh
import launch as boat
from launch import (Yard, X, Y, Z, STEEL, BRASS, CAST, SLATE, TYRE, GEL,
                    INK, HONEY, BLUE, RED, WEB, BONE, mottle, sat)

CENTRE = np.array([-.802, .591, 0.])
SWIVEL = np.array([-.058, -.115, .917])
EYES = np.array([0., -.204, .780])
MOUNTS = {'SM_LaunchRack': (0., 0., 0.), 'SM_LaunchBottle': (0., 0., 0.),
          'SM_LaunchReg': tuple(CENTRE+SWIVEL), 'SM_LaunchMask': tuple(CENTRE+EYES)}
# Rotate about this line from the swivel to the bite to settle the service
# loop out to the right of the diver, after passing the arm through it.
BITE = np.array([0., .420, .939])
SETTLE_AXIS = (BITE-SWIVEL)/np.linalg.norm(BITE-SWIVEL)
SETTLE_DEG = -43.
# Rest rotations in UE degrees (Pitch, Yaw, Roll). Others are identity.
STOW = {'SM_LaunchReg': (0., 0., 103.), 'SM_LaunchMask': (90., -90., 0.)}
RUBBER = ('20272a', .64, .02, .44)
GRAPHITE = ('354046', .43, .12, .32)
BLACK = ('10181b', .68, .01, .35)
PETROL = ('378e89', .40, .19, .39)
AMBER = ('e7a03a', .45, .05, .45)


def append(dst, src, shift=None):
    p, t, uv, aux, c = src
    dst.add(p if shift is None else p+shift, t-t.min(), (c, aux), uv)


def split():
    # Keep launch.tanks intact: the last boot, wraps and valve form the
    # final contiguous group, beginning with the 210 mm rolled boot rim.
    fixed, tanks, bottle = Yard(), Yard(), Yard()
    boat.console(fixed)
    boat.bracket(fixed)
    boat.locker(fixed)
    boat.tanks(tanks)
    forward = CENTRE-boat.DATUM
    boots = [i for i, (p, *_) in enumerate(tanks.parts)
             if len(p) == 6*37 and np.allclose(p.min(0), forward+[-.105, -.105, .199])]
    if len(boots) != 1:
        raise ValueError('Expected one forward cylinder boot in the launch cradle')
    for i, part in enumerate(tanks.parts):
        append(fixed if i < boots[0] else bottle, part)
    boat.ladder(fixed, Yard())
    for finish in (boat.deck, boat.rails, boat.mooring, boat.reel,
                   boat.field_details, boat.handset):
        finish(fixed)
    for k in (fixed, bottle):
        boat.tarnish(k)
        for p, *_ in k.parts:
            p += boat.DATUM
    return fixed, bottle


def finish(k):
    # The small parts are drawn in millimetres. Convert their length UVs
    # along with the stock, keeping angular unwraps and cord repeats intact.
    for p, _, uv, aux, c in k.parts:
        p *= .001
        uv[:, np.max(abs(uv), axis=0) > 40] *= .001
        x, y, z = p.T
        salt = mottle(265*x+122*y, 290*z-175*y)
        high = mottle(85*x+16*z, 65*z-92*y)
        wear = sat((salt-.61)*4)*sat((high-.33)*3.1)*aux[:, 1]
        c[:, :3] *= (.93+.17*high)[:, None]
        c[:, :3] += (wear*.093)[:, None]*[1., .86, .65]
        c[:, 3] = sat(c[:, 3]+wear*.24)
    boat.tarnish(k)


def periodic(points, count):
    loop = [*points, points[0]]
    return CubicSpline(np.arange(len(loop)), loop, bc_type='periodic')(
        np.linspace(0., len(points), count+1))


def contour(k, rows, col, sign=1):
    p = np.stack(rows)
    uv = []
    for axis in (0, 1):
        ds = np.linalg.norm(np.diff(p, axis=axis, prepend=p.take([0], axis=axis)), axis=2)
        uv.append(ds.cumsum(axis)*.014)
    k.panel(*np.moveaxis(p, 2, 0), col, sign, uv=np.stack(uv, -1))


def glass(k, side):
    # Cheek end swept down; pinched medial corner leaves a nose well.
    yz = periodic([(8, 13), (11, 21), (23, 24), (45, 23), (59, 20),
                   (64, 13), (63, -3), (57, -18), (46, -26), (31, -27),
                   (22, -21), (16, -9), (10, 2)], 52)

    def loop(r, dx):
        y, z = ([36., 0.]+(yz-[36., 0.])*r).T
        return np.c_[29.-.142*y+.057*z+dx, side*y, z]

    # Glass is front-facing only so a wearer can see out from behind it.
    # The reflected sky and dark water live in the crystal's own pigment.
    crystal = ('144258', .15, .28, .016)
    contour(k, [loop(r, .8*(1-r*r)) for r in np.linspace(.07, 1.02, 19)], crystal, -side)
    ring = loop(.07, .8*(1-.07**2))[:-1]
    j = np.arange(len(ring))
    tri = np.c_[0*j, j+1, (j+1) % len(j)+1]
    p = np.vstack((loop(0., .8)[0], ring))
    k.add(p, tri[:, [0, 2, 1]] if side > 0 else tri, crystal, p[:, 1:]*.017)
    for p, _, _, _, c in k.parts[-2:]:
        x, y, z = p.T
        a = z+.29*y
        haze = .095+.47*sat((a+17)/49)+.39*np.exp(-((a-14)/6)**2)
        haze += .43*np.exp(-((a-25)/2.3)**2)
        c[:, :3] = (haze*haze)[:, None]*[.46, .83, .91]+[.003, .012, .019]
    for colour, shape in [
        (BLACK, [(.98, 1), (.99, 2), (1.048, 2.4), (1.09, 1), (1.10, -5),
                 (1.04, -6), (.98, -4), (.98, 1)]),
        (GRAPHITE, [(1.035, -5), (1.045, 2), (1.076, 3.2), (1.145, 3.4),
                    (1.189, 2.3), (1.219, -3), (1.20, -8), (1.145, -10),
                    (1.04, -8), (1.035, -5)]),
        (PETROL, [(1.083, 3.25), (1.094, 3.75), (1.129, 3.75), (1.14, 3.25)])]:
        contour(k, [loop(r, dx) for r, dx in shape], colour, -side)


def skirt(k):
    edge = [(0, 31), (21, 33), (45, 32), (63, 26), (71, 13), (70, -7),
            (61, -25), (46, -34), (29, -35), (17, -40), (0, -46)]
    y, z = periodic(edge+[(-a, b) for a, b in edge[-2:0:-1]], 88).T
    for col, shape in [
        (RUBBER, [(12, 1), (14, .97), (16, .91), (13, .87), (7, .87),
                  (-4, .94), (-9, .98), (-12, 1.02), (-13, 1.07), (-11, 1.09),
                  (-9, 1.069), (-7, 1.034), (0, 1.014), (6, 1), (12, 1)]),
        (BLACK, [(-3, .96), (-12, .91), (-15, .89), (-16, .906), (-13, .936), (-5, 1)])]:
        rows = []
        for dx, r in shape:
            recess = (y/75)**2*(5+14*sat((13-dx)/22))
            rows.append(np.c_[dx-recess, y*r, z*r])
        # Split the thin return lip at its folds so normals on opposite
        # sides of the silicone do not cancel at the leading edge.
        if col == BLACK:
            for i in range(len(rows)-1):
                contour(k, rows[i:i+2], col)
        else:
            contour(k, rows, col)
    # Squeeze pocket. Three rounded facets for the bridge and nostrils.
    rows = []
    for z, width, reach, heel in [(-47, 13, 24, 5), (-46, 18, 38, 2),
                                   (-42, 21, 47, 0), (-36, 20, 50, 2),
                                   (-26, 17, 47, 4), (-11, 12, 39, 8),
                                   (2, 8, 33, 12), (13, 6, 29, 13), (24, 7, 26, 12)]:
        span = reach-heel
        a, b = periodic([(reach, 0), (reach-.1*span, .53), (reach-.36*span, .92),
                         (heel+.2*span, .91), (heel, 0), (heel+.2*span, -.91),
                         (reach-.36*span, -.92), (reach-.1*span, -.53)], 32).T
        rows.append(np.c_[a, b*width, a*0+z])
    contour(k, rows, RUBBER, -1)
    cap(k, rows[0], RUBBER, True)
    cap(k, rows[-1], RUBBER)
    k.box((22, 0, 20), (17, 19, 17), 5, GRAPHITE)
    k.box((20, 0, 29), (11, 27, 4), 1.7, PETROL)


def cap(k, ring, col, reverse=False):
    p = np.vstack([np.mean(ring[:-1], axis=0), ring[:-1]])
    j = np.arange(len(p)-1)
    t = np.c_[0*j, j+1, (j+1) % len(j)+1]
    k.add(p, t[:, [0, 2, 1]] if reverse else t, col, p[:, :2]*.013)


def band(k, centres, width, col):
    # A flat belt with rolled edges, not a tube. Follow its neutral axis.
    mid = CubicSpline(np.arange(len(centres)), centres)
    arc = np.linspace(0, len(centres)-1, len(centres)*6)
    across = mesh.unit(np.cross(mid(arc, 1), Z))
    up = np.cross(across, mesh.unit(mid(arc, 1)))
    section = periodic([(1.35, 0), (1.35, .74), (1, .966), (0, 1),
                        (-1, .966), (-1.35, .74), (-1.35, 0), (-1.35, -.74),
                        (-1, -.966), (0, -1), (1, -.966), (1.35, -.74)], 16)
    contour(k, [mid(arc)+x*across+z*width*.5*up for x, z in section], col, -1)


def mask(k):
    skirt(k)
    for s in (-1, 1):
        glass(k, s)
        a = np.array([3., 73*s, 4.])
        k.box(a, (25, 16, 25), 5, RUBBER)
        k.box(a-9*X+s*6*Y, (27, 8, 23), 3, GRAPHITE)
        k.box(a-8*X+s*10*Y, (12, 4, 14), 2, BLUE)
        k.shaft(a-13*Z, a+13*Z, 4, CAST, n=12)
        for i in range(3):
            k.box(a-(5+3*i)*X+s*12*Y, (1.2, 1.4, 10), .55, PETROL, N=2)
        k.box((-41, s*85, 6), (57, 2.8, 16), 1, RUBBER, (0, 4, 0), 2)
        for i in range(9):
            k.box((-26-4*i, s*86.5, 5+i*.27), (1.4, 1.4, 13), .6, GRAPHITE, N=2)
        k.box((-63, s*83, 8), (7, 11, 20), 2, TYRE)
    for level in (-1, 1):
        points = [(-12, 79, 4+level*4), (-45, 81, 7+level*4.5),
                  (-80, 90, 10+level*5.7), (-121, 97, 13+level*9),
                  (-153, 98, 16+level*15), (-193, 91, 18+level*21),
                  (-228, 70, 19+level*26), (-246, 40, 20+level*28),
                  (-251, 0, 20+level*29)]
        band(k, points+[(x, -y, z) for x, y, z in points[-2::-1]], 10, RUBBER)


    # Feathered seal: relief for the nose and brow, deeper around the temples.
    # Compress only the inner skirt; leave the glass and outer bevel planar.
    for p, *_ in k.parts:
        x, y, z = p.T
        need = np.interp(abs(y), [0, 10, 15, 20, 25, 30, 36, 44, 50, 56, 63],
                         [13, 12, 9.5, 4, -6, -13, -16, -20, -23, -29, -33])
        need -= sat((z+19)/23)*sat((28-abs(y))/13)*17
        x += sat((x+44)/11)*sat((24-x)/40)*np.maximum(need+16+(y/75)**2*20, 0)


def union(k, origin, axis, length=32):
    # Wrench flats, plated ferrule, stepped rubber strain relief.
    for a, b, r, end, n, col in [(0, 7, 11, 11, 6, BRASS), (6, 12, 9, 9, 18, STEEL),
                                  (10, 17, 10, 10, 6, CAST), (16, 23, 9, 8, 18, STEEL),
                                  (22, length, 8.5, 6.7, 18, RUBBER)]:
        k.shaft(origin+a*axis, origin+b*axis, r, col, end, n)
    for a in range(25, length-1, 4):
        k.ring(origin+a*axis, axis, 8.5-1.8*(a-22)/(length-22), .66, GRAPHITE, 16, 6)


def first_stage(k):
    valve = 917*Z
    for a, b, r, c, n, g in [(49, 65, 14, STEEL, 24, 0), (59, 78, 24, BLACK, 64, .055),
                            (75, 83, 18, CAST, 24, 0), (81, 98, 13, BRASS, 8, 0)]:
        k.shaft(valve-a*Y, valve-b*Y, r, c, n=n, grip=g)
    body = valve-115*Y
    k.shaft(body-42*Z, body+38*Z, 24, GRAPHITE, 23, 36)
    for z, h, r, col in [(-43, 9, 22, STEEL), (-36, 4, 25, RUBBER),
                         (-5, 7, 24.7, CAST), (21, 4, 24.7, BRASS),
                         (26, 13, 24, STEEL), (38, 6, 21, RUBBER), (42, 3, 17, CAST)]:
        k.shaft(body+z*Z, body+(z+h)*Z, r, col, n=28)
    k.bolt(body+45*Z, Z, 9)
    for z in (-18, 12):
        k.shaft(body+z*Z-21*Y, body+z*Z-27*Y, 10, CAST, n=18)
        k.shaft(body+z*Z-26*Y, body+z*Z-28*Y, 8, BRASS, n=6)
        k.shaft(body+z*Z-27*Y, body+z*Z-28.3*Y, 3.8, INK, n=6)
    k.shaft(body-20*X, body-48*X, 13, STEEL, n=20)
    k.shaft(body-31*X, body-43*X, 14, BRASS, n=6)
    k.shaft(body-43*X, body-58*X, 12, SLATE, n=24)
    k.ring(body-54*X, X, 11.6, 1, PETROL, 24, 7)


def carrier(k):
    # Neck guard, pickup and the forks supporting the mask cheek seal.
    k.shaft(852*Z, 862*Z, 38, SLATE, n=32)
    k.ring(855*Z, Z, 38, 1.8, CAST)
    for s in (-1, 1):
        k.cord([(24*s, 12, 857), (47*s, 26, 861), (64*s, 38, 879),
                (67*s, 42, 939), (67*s, 35, 1018), (67*s, -2, 1030),
                (67*s, -70, 1030)], 7.5, STEEL, 14, 5)
        k.shaft((s*55, -70, 1030), (s*75, -70, 1030), 13, CAST, n=20)
        k.bolt(np.array([s*75., -70., 1030.]), s*X, 8)
        k.ring((s*54, -70, 1030), X, 11.5, 1.5, AMBER, 24, 7)
        k.cord([(s*64, -66, 661), (s*89, -88, 685), (s*108, -120, 722),
                (s*112, -182, 744), (s*105, -224, 745),
                (s*80, -233, 745)], 5, STEEL, 14, 5)
        k.shaft((s*93, -232, 745), (s*44, -232, 745), 6, GRAPHITE, n=16)
        k.shaft((s*74, -232, 745), (s*44, -232, 745), 7.72, TYRE, n=20)
        k.ring((s*79, -232, 745), X, 6, 1, AMBER, 20, 6)
    k.shaft((-55, -70, 1030), (55, -70, 1030), 12, RUBBER, n=48)
    for side in (-1, 1):
        # Salt in the corners of the riveted hard stops; no added girth
        # where the fingers close on the 24 mm round grip.
        for y in (-37, -31, -25):
            k.ring((67*side, y, 1030), Y, 7.55, .81, BRASS, 24, 6)
    # Low-profile dorsal shoe for a harness dock. Clear of the rear pads.
    k.box((0, 91, 515), (91, 13, 217), 6, INK)
    k.box((0, 103, 502), (52, 22, 169), 6, SLATE)
    k.box((0, 111.2, 502), (41, 12.5, 151), 5, WEB)
    # Rubber rest under the purge. Open on the inboard side so the
    # entire demand branch can swing away without unlatching a clip.
    k.cord([(45, -82, 369), (51, -100, 345), (42, -126, 311),
            (25, -160, 297), (0, -213, 299)], 5, CAST, 14, 5)
    k.box((0, -217, 300.9), (50, 49, 12), 5, RUBBER)
    k.box((0, -217, 307.2), (46, 42, 6.4), 3, TYRE)
    k.box((0, -240, 301), (30, 4, 6), 1.8, HONEY)
    for s in (-1, 1):
        k.box((32*s, 97, 515), (16, 9, 203), 4, WEB)
        for z in (428, 601):
            k.bolt(np.array([32*s, 101, z]), Y, 6)


def stamp(k, c, value, scale, col):
    # Small pad-printed scale marks. Strokes share one plane with no ink
    # doubled up at the joins. Seen from port, +X runs to the left.
    font = {'0': 'abcefg', '1': 'cf', '2': 'acdeg', '3': 'acdfg',
            '4': 'bcdf', '5': 'abdfg', '6': 'abdefg'}
    text = str(value)
    for i, char in enumerate(text):
        centre = c+X*(.5*(len(text)-1)-i)*2.65*scale
        for segment in font[char]:
            x, z, horiz = [(0, 1.65, 1), (-.88, .82, 0), (.88, .82, 0),
                            (0, 0, 1), (-.88, -.82, 0), (.88, -.82, 0),
                            (0, -1.65, 1)]['abcdefg'.index(segment)]
            a = centre+(-x*X+z*Z)*scale
            u = X*scale*(.78 if horiz else .225)
            v = Z*scale*(.23 if horiz else .53)
            k.add([a-u-v, a+u-v, a+u+v, a-u+v], np.array([[0, 1, 2], [0, 2, 3]]),
                  col, [(0, 0), (.04, 0), (.04, .1), (0, .1)])


def dial(k, c, scale, depth):
    # Ivory pressure gauge and its smaller dark depth companion. Index
    # lengths and stamp marks are physical; there are no texture decals.
    for a, b, r, col in [(-18, 6, 32, RUBBER), (4, 9, 30, CAST),
                         (7, 10, 28, BLACK), (9, 10.2, 25, SLATE if depth else BONE)]:
        k.shaft(c-a*scale*Y, c-b*scale*Y, r*scale, col, n=32)
    k.ring(c-10.4*scale*Y, Y, 27*scale, 1.6*scale, STEEL, 36, 8)
    colour = BONE if depth else INK
    for i, t in enumerate(np.linspace(2.39, -2.39, 31)):
        u = np.sin(t)*X+np.cos(t)*Z
        v = np.cos(t)*X-np.sin(t)*Z
        large = i % 5 == 0
        if large:
            value = (10 if depth else 50)*(i//5)
            stamp(k, c+(12.2*u-10.54*Y)*scale, value, scale, colour)
        r = 17 if large else 20
        a = c+(r*u-10.65*Y)*scale
        w = (1.38 if large else .54)*scale*v
        d = (23-r)*scale*u
        k.add([a-w, a+w, a+w+d, a-w+d], np.array([[0, 1, 2], [0, 2, 3]]),
              RED if (i >= 25 if depth else i <= 5) else colour,
              [(0, 0), (.04, 0), (.04, .1), (0, .1)])
    pointer = c-11.4*scale*Y
    u = mesh.unit(np.array([[-.70, 0., .83] if not depth else [.69, 0., -.72]]))[0]
    k.shaft(pointer-6*scale*u, pointer+19*scale*u, 1.65*scale, AMBER if depth else RED,
            .48*scale, n=9)
    k.shaft(c-10*scale*Y, c-13*scale*Y, 3.1*scale, BRASS, n=14)


def pod(k):
    c = np.array([122., -99., 583.])
    k.box(c+10*Y+23*Z, (58, 33, 99), 15, RUBBER)
    k.box(c+20*Y+63*Z, (64, 15, 20), 6, WEB, (0, 0, 22))
    k.box(c+6*Y+74*Z, (36, 21, 14), 5, TYRE)
    k.shaft(c+15*Y+74*Z, c-8*Y+74*Z, 5, CAST)
    k.bolt(c-7*Y+74*Z, -Y, 5)
    k.cord([(67, -67, 660), (86, -73, 660), (99, -86, 643), (126, -86, 634)], 5, WEB)
    dial(k, c, 1., False)
    dial(k, c+55*Z-2*Y, .78, True)
    union(k, np.array([21., -115., 902.]), X, 43)
    union(k, c+5*Y-28*Z, -Z, 39)
    k.cord([(60, -115, 902), (129, -115, 890), (171, -107, 833),
            (185, -71, 687), (179, -72, 507), (157, -87, 455),
            (125, -94, 469), (122, -94, 521)], 5.3, RUBBER, 12, 6)
    for z in (660, 701):
        k.shaft((185, -72, z), (185, -72, z+7), 6.4, HONEY, n=14)



def demand(k):
    # Drawn deployed. Origin at the hose rotary union on the diver's right.
    a = SWIVEL*1000
    # Ball elbow: centre stays in the socket throughout the two rotations.
    angles = np.linspace(-1.48, 1.48, 13)
    k.lathe(a, X, [(11*np.sin(t), 11*np.cos(t)) for t in angles], CAST, 24)
    union(k, a-4*X, -X, 43)
    k.cord([(-98, -115, 917), (-143, -108, 927), (-162, -56, 976),
            (-165, 58, 1124), (-165, 198, 1150), (-165, 313, 1136),
            (-148, 409, 1084), (-103, 457, 1035), (-60, 468, 997)], 6.2, RUBBER, 14, 7)
    valve_start = len(k.parts)
    c = np.array([0., 473., 938.])
    union(k, c-37*X, -X, 47)
    k.shaft(c-45*X, c+46*X, 12, CAST, n=24)
    k.shaft(c+39*X, c+60*X, 13, TYRE, 11, n=36, grip=.06)
    k.shaft(c+56*X, c+61*X, 8, BRASS, n=16)
    k.box(c-11*Y-25*Z, (104, 28, 22), 10, RUBBER)
    for s in (-1, 1):
        q = c+49*s*X-10*Y-25*Z
        k.shaft(q-6*s*X, q+9*s*X, 12, GRAPHITE, 13, 20)
        k.shaft(q+8*s*X, q+9.4*s*X, 9, BLACK, n=16)
        for j in range(-1, 2):
            k.box(q+9.6*s*X+4*j*Z, (1.4, 15, 1.4), .5, TYRE, N=2)
    for l, h, r, end, col in [(-25, 7, 23, 36, GRAPHITE), (1, 12, 35, 37, RUBBER),
                               (11, 18, 37, 34, AMBER), (15, 20, 32, 31, BLACK),
                               (19, 24, 21, 19, GRAPHITE), (23, 26, 13, 12, RUBBER)]:
        k.shaft(c+l*Y, c+h*Y, r, col, end, 48)
    k.ring(c+20*Y, Y, 29, 1.5, CAST)
    k.ring(c+24*Y, Y, 15, 1, PETROL)
    for t in np.arange(16)*np.pi/8:
        u = np.cos(t)*X+np.sin(t)*Z
        v = np.cos(t)*Z-np.sin(t)*X
        k.shaft(c+19*u+2*v+21*Y, c+29*u-2*v+20*Y, 2, GRAPHITE, 1.5, 8)
    for i in range(-2, 3):
        half = np.sqrt(90-12*i*i)
        k.shaft(c+26*Y+3*i*Z-half*X, c+26*Y+3*i*Z+half*X, .68, GRAPHITE, n=8)
    # Flex coupling and flared bite skirt, two gum pads.
    k.box(c-28*Y+1*Z, (37, 27, 24), 9, BLACK)
    k.box(c-31*Y+1*Z, (40, 6, 27), 3, CAST)
    k.box(c-40*Y+1*Z, (53, 10, 26), 5, RUBBER)
    for s in (-1, 1):
        k.box(c-50*Y+19*s*X+Z, (12, 20, 7), 3, TYRE, (0, 0, 9*s))
    # Swivel at the inlet lets the exhaust tee sit level when the loop
    # drops. In the stored/raised position the second stage is canted.
    angle = -np.deg2rad(SETTLE_DEG)
    for p, *_ in k.parts[valve_start:]:
        q = p-a
        u = SETTLE_AXIS
        p[:] = a+q*np.cos(angle)+np.cross(u, q)*np.sin(angle)+np.outer(q@u,u)*(1-np.cos(angle))
    for p, *_ in k.parts:
        p -= a


def build(lib):
    fixed, bottle = split()
    gear, face, reg = Yard(), Yard(), Yard()
    first_stage(gear)
    carrier(gear)
    pod(gear)
    demand(reg)
    mask(face)
    for stock in (gear, face, reg):
        finish(stock)
    for part in gear.parts:
        append(bottle, part, CENTRE)
    fixed.write(lib, 'SM_LaunchRack')
    bottle.write(lib, 'SM_LaunchBottle')
    reg.write(lib, 'SM_LaunchReg')
    face.write(lib, 'SM_LaunchMask')


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    target = parser.parse_args().output
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        parser.error('output must be new or empty')
    inventory = Assets(target)
    build(inventory)
    inventory.commit()
