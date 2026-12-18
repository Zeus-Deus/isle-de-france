"""Radial depth gauge and forward inspection light for the left wrist.

Author in mm, in the unmirrored forearm frame. +Z points along the barrel
and toward the hand, +Y faces out through the bezel. The two independent
hands point toward -X before animation: negate clockwise angles for UE pitch.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets, block, mesh
from hardware import Kit

X, Y, Z = np.eye(3)
DEPTH = np.array([-1., 50., -54.])
AIR = DEPTH + 8.5*X
LIGHT = np.array([-40., 33., -8.])

# sRGB, roughness, metal, salt exposure
BOOT = ('23282a', .63, .02, .38)
BAND = ('303639', .69, .03, .44)
SEAL = ('131819', .54, .02, .21)
RIM = ('646d70', .37, .82, .46)
EDGE = ('bcb8a8', .28, .81, .38)
BRASS = ('b79251', .35, .76, .47)
GUN = ('3d484b', .36, .72, .43)
LACQUER = ('174045', .35, .44, .47)
INK = ('132329', .36, .11, .047)
BONE = ('fff1c8', .49, .04, .23)
TICK = ('dfddbf', .47, .07, .16)
AMBER = ('ffb12f', .38, .08, .27)
DANGER = ('f45634', .42, .05, .24)
AQUA = ('83e2d3', .38, .05, .15)


class Bench(Kit):
    # Negative salt exposure is reserved on this material for the thickness
    # of the luminous paint. Mark only complete pieces; no bleed down an edge.
    marking = False

    def add(self, p, t, col, uv=None, density=1.):
        super().add(p, t, col, uv, density)
        if self.marking and isinstance(col[0], str):
            deposit = {BONE: .26, TICK: .14, AMBER: .43, AQUA: .31, DANGER: .13}.get(col)
            if deposit is not None:
                self.parts[-1][3][:, 1] = -deposit

    def finish(self, lib, name):
        for p, _, _, _, _ in self.parts:
            p *= .001
        self.write(lib, 'SM_Depth'+name, mat='M_DepthEnamel')

    def pad(self, at, size, bevel, col, turn=None, n=2):
        start = len(self.parts)
        self.box(at, size, bevel, col, turn, N=n)
        for _, _, uv, _, _ in self.parts[start:]:
            uv *= .001

    def spin(self, at, axis, profile, col, n=72, grip=0.):
        self.lathe(at, axis, profile, col, n, grip)
        # Chart by distance around the section, including horizontal flanges.
        uv = self.parts[-1][2].reshape(-1, n+1, 2)
        uv[:, :, 1] = .015*np.r_[0., np.linalg.norm(np.diff(profile, axis=0), axis=1).cumsum()][:, None]
        # Salt haze in the cuts, rubbed metal along the proud turned edges.
        # Keep the field of the dial and the high-contrast paint untouched.
        if n >= 72 and col in (EDGE, RIM, GUN, LACQUER, AMBER, BOOT, BAND):
            p, _, _, finish, tone = self.parts[-1]
            x, y, z = p.T
            grain = .53*np.sin(1.43*x+.91*y-.57*z)+.47*np.cos(.36*x-.78*y+1.92*z)
            tone[:, :3] *= 1.+.129*grain[:, None]
            tone[:, 3] += .053*grain
            if col not in (BOOT, BAND):
                radius = np.repeat(np.array(profile)[:, 1], n+1)
                wear = np.maximum(0., grain-.68)*np.clip(1.-(radius.max()-radius)*1.44, 0., 1.)
                tone[:, :3] += wear[:, None]*[.59, .54, .42]
                finish[:, 0] += wear*.53

    def button(self, at, axis, r, h, col, n=32):
        d = min(r*.21, h*.29)
        self.spin(at, axis, [(0, .009), (0, r-d), (d, r), (h-d, r),
                            (h-.24*d, r-.24*d), (h, r-d), (h, .009)], col, n)


def strap(k):
    # Cubic oval fitted over the last exposed span of the forearm. Keep the
    # inner edge soft and carry a thin raised welt along each outer edge.
    def surface(a, z, offset):
        w = (z+54.)/14.
        x = 1.196-.393*w-.176*w*w+.070*w**3
        y = .208-.547*w+.119*w*w+.094*w**3
        rx = 24.016-2.564*w+.412*w*w+.136*w**3
        ry = 30.163-.136*w-.541*w*w-.201*w**3
        # Rubber follows the ridge of the tendon rather than cutting it.
        r = (offset+.27*np.sin(7*a-.03*z)+.34*np.cos(5*a+.11*(2.799+.474*w))
             +.74*np.exp(-((a+1.32-.33*np.cos(z*.042))/.099)**2))
        return np.stack([x+(rx+r)*np.cos(a), y+(ry+r)*np.sin(a), z], -1)

    profile = [(-13.1, 1.3), (-12.95, 2.85), (-12.62, 3.28), (-12.18, 3.42),
               (-11.6, 3.42), (-11.33, 3.07), (-10.9, 3.01), (-10.6, 3.19),
               (-9.8, 3.25), (-9.5, 3.36), (-8.9, 3.4), (-7.9, 3.26), (-5., 3.26), (-2., 3.26)]
    profile += [(-z, d) for z, d in reversed(profile)]
    profile += [(13., .86), (12.65, .49)] + [(z, .255) for z in np.linspace(12.1, -12.1, 13)]
    profile += [(-12.65, .49), (-13., .86), profile[0]]
    z, r = np.array(profile).T
    a, s = np.meshgrid(np.linspace(-np.pi, np.pi, 137), z-54.)
    k.add(surface(a, s, r[:, None]), mesh.grid(*s.shape)[:, [0, 2, 1]], BAND,
          np.stack([a*.32, s*.017], -1), np.where(r[:, None]+a*0 > 3.33, 1.27, 1.))

    # A curved, folding clasp below the wrist. Raised lip, keeper and pins.
    def fold(mid, width, length, radius, col):
        end = [(-length, 2.84), (-length, radius-.6), (-length+.52, radius), (-length+1., radius)]
        section = end + [(v, radius) for v in np.arange(-length+2., length-1., 2.)]
        section += [(-d, r) for d, r in end[::-1]]
        a, t = np.meshgrid(mid+np.linspace(-width, width, 33), np.arange(len(section)))
        z, r = np.array(section).T
        p = surface(a, z[:, None]+0*a-54., r[:, None])
        k.add(p, mesh.grid(*a.shape)[:, [0, 2, 1]], col, np.stack([a*.45, t*.027], -1))
        for side in [0, -1]:
            edge = p[1:-1, side]
            base = surface(a[1:-1, side], z[1:-1]-54., 2.68)
            b = np.stack((base, edge), 1)
            k.add(b, mesh.grid(len(b), 2)[:, [0, 2, 1] if side==0 else [0, 1, 2]], col,
                  np.stack([b[..., 2]*.014, b[..., 1]*.015], -1))
    fold(-np.pi/2, .55, 12.54, 4.65, GUN)
    fold(-1.60, .435, 10.1, 5.40, RIM)
    fold(-1.18, .056, 11., 6.4, EDGE)
    fold(-2.39, .105, 12.32, 5.64, BOOT)
    for z in [-60.5, -47.5]:
        k.button([-6.3, -31.4, z], [-.3, -1., 0.], 1.57, 4.21, EDGE)
    for angle in (.35, np.pi-.35):
        for i in range(-2, 3):
            fold(angle+i*.117, .036, 8.8, 3.96, BOOT)


def housing(k):
    # Rubber saddle rolls onto both edges of the band. The curved shoe
    # fills the depth between the boot and the smaller radius below it.
    k.pad([-1., 34.6, -54.], [42., 5.5, 29.], 2.6, BOOT, n=4)
    for side in (-1, 1):
        k.pad([side*17., 30.6, -54.], [12., 9., 25.8], 3.6, BOOT,
              (0., 0., -side*30.), n=4)
    o = DEPTH-50*Y
    k.spin(o, Y, [(33.8, .01), (33.8, 21.), (34., 23.), (35.2, 26.3), (36.8, 28.5),
                  (38., 29.7), (39.4, 30.15), (40.4, 30.18), (41., 29.8), (41.3, 29.72),
                  (41.8, 30.18), (46.4, 30.3), (47.8, 30.05), (48.5, 29.5), (48.9, 28.),
                  (48.95, 25.3), (47.5, 25.), (47.5, .01)], BOOT, 144)
    k.spin(o, Y, [(38.9, 29.45), (39.8, 30.03), (40.5, 30.05), (40.9, 29.5)], GUN, 120)
    k.spin(o, Y, [(42.4, 29.84), (43., 30.27), (43.8, 30.36), (46., 30.36),
                  (46.7, 30.21), (47.4, 29.72)], BAND, 192, .012)
    k.spin(o, Y, [(48.4, 28.8), (49.1, 29.24), (50.9, 29.24), (51.75, 29.),
                  (52.22, 28.1), (52.24, 26.68), (52.08, 26.35), (51.35, 25.91),
                  (49.7, 25.88), (48.48, 25.32)], RIM, 144)
    k.spin(o, Y, [(51.57, 29.13), (51.98, 28.79), (52.32, 28.18), (52.32, 27.96),
                  (52.17, 27.81)], EDGE, 144)
    k.spin(o, Y, [(51.67, 26.36), (51.79, 25.95), (51.26, 25.44), (50., 25.16),
                  (48.4, 25.14)], SEAL, 144)
    k.spin(o, Y, [(51.14, 25.46), (51.08, 25.34), (50.8, 25.29), (50.65, 25.31)], BRASS, 144)
    for a in [49., 131., 229., 311.]:
        v = radial(a)
        c = o+27.14*v+52.12*Y
        k.button(c, Y, .914, .21, SEAL)
        k.button(c+.12*Y, Y, .764, .31, EDGE)
        k.pad(c+.435*Y, [1.32, .072, .243], .031, GUN, [0., a*3.1, 0.])
    # Interrupted witness stripe in the rim, rubbed through at its crown.
    for a in [-3.6, 0., 3.6]:
        k.pad(o+27.04*radial(a)+52.25*Y, [1.28, .155, .77], .058,
              AMBER if a else BONE, [0., a, 0.])


def radial(a):
    t = np.deg2rad(a)
    return Z*np.sin(t)-X*np.cos(t)


def paint(k, centre, path, width, col=BONE, level=49.19):
    # A thin raised stroke of enamel, laid along a hand-drawn centreline.
    # Miter the corners and roll the pigment under both long edges.
    p = np.array(path, float)
    tangent = np.diff(p, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    closed = np.allclose(p[0], p[-1])
    before = np.vstack([tangent[-1] if closed else tangent[0], tangent])
    after = np.vstack([tangent, tangent[0] if closed else tangent[-1]])
    bisect = before+after
    normal = bisect[:, [1, 0]]*[1., -1.]/np.maximum(.4, np.sum(before*bisect, axis=1))[:, None]
    off = np.array([-.5, -.43, .43, .5])*width
    xy = p[:, None, :]+normal[:, None, :]*off[None, :, None]
    h = np.array([48.98, level, level, 48.98])
    q = centre+xy[..., :1]*Z-xy[..., 1:]*X+(h[:, None]-50.)*Y
    density = .97+.044*np.sin(q[..., 0]*6.4+q[..., 2]*1.3)
    k.add(q, mesh.grid(len(p), 4), col, q[..., [0, 2]]*.021, density)


def letter(k, c, digit):
    def curve(*controls):
        a, b, d, e = np.array(controls)
        t = np.linspace(0., 1., 10)[:, None]
        return list((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*d+t**3*e)
    if digit == 0:
        t = np.linspace(0., np.pi*2, 33)
        def rounded(x):
            return np.sign(x)*np.abs(x)**.8
        line = np.stack([1.23*rounded(np.sin(t)), 2.01*rounded(np.cos(t))], -1)
    elif digit == 1:
        line = [(-1.25, 1.03), (.14, 2.01), (.14, -2.04)]
        paint(k, c, [(-1.15, -2.), (1.29, -2.)], .82, level=49.23)
    elif digit == 2:
        line = curve((-1.21, 1.03), (-.93, 2.56), (1.23, 2.39), (1.23, .95))
        line += curve((1.23, .95), (1.23, .06), (.02, -.49), (-1.24, -1.98))[1:]
        line += [(1.49, -1.98)]
    elif digit == 3:
        line = [(-1.31, 1.98), (1.18, 1.98), (-.34, .21)]
        line += curve((-.34, .21), (.78, .35), (1.27, -.09), (1.27, -.89))[1:]
        line += curve((1.27, -.89), (1.27, -2.2), (-.48, -2.42), (-1.28, -1.46))[1:]
    elif digit == 4:
        line = [(.43, 2.31), (-1.35, -.68), (1.58, -.68)]
        paint(k, c, [(.79, 1.33), (.79, -2.38)], .89, level=49.24)
    else:
        line = [(1.31, 2.), (-.98, 2.), (-1.12, .09)]
        line += curve((-1.12, .09), (.13, .81), (1.26, .36), (1.26, -.8))[1:]
        line += curve((1.26, -.8), (1.26, -2.14), (-.14, -2.44), (-1.27, -1.48))[1:]
    paint(k, c, line, .932)


def dial(k):
    k.marking = True
    k.spin(DEPTH, Y, [(-1.7, .01), (-1.7, 25.57), (-1., 25.57), (-1., 24.7),
                     (-1., 19.), (-1., 12.), (-1., .01)], INK, 144)
    for i in range(51):
        major = i%10 == 0
        half = i%5 == 0
        a = -125.+i*5.
        length, width = (3.74, 1.22) if major else (2.96, .93) if half else (1.83, .51)
        c = DEPTH+radial(a)*(24.65-length*.5)-.934*Y
        k.pad(c, [length, .27, width], .085, BONE if half else TICK, [0., a, 0.])
        if major:
            h = DEPTH+radial(a)*(16.35 if i else 16.8)
            if i:
                letter(k, h-1.946*Z, i//10)
                h = h+1.946*Z
            letter(k, h, 0)
    # Beyond fifty, stop the hand at the isolated red gate rather than
    # letting an overrun come back around toward the surface marking.
    for a in [132., 135.5, 139.]:
        k.pad(DEPTH+radial(a)*22.73-.93*Y, [3.81, .25, .856], .077, DANGER, [0., a-9., 0.])
    for a in [-132., 144.]:
        p = DEPTH+radial(a)*21.6-Y
        k.button(p, Y, .699, 1.85, BRASS)
        k.button(p+1.73*Y, Y, .55, .28, EDGE)
    # Hand-lettered unit just after zero, clear of the main sweep.
    c = DEPTH+9.34*X-8.58*Z
    for dx in [-1.01, 1.01]:
        t = np.linspace(0., np.pi, 12)
        paint(k, c+dx*Z, [(-1.01, -1.22), *zip(-1.01*np.cos(t), .26+.99*np.sin(t)),
                           (1.01, -1.22)], .671, TICK, 49.17+dx*.016)
    # Breath reserve is intentionally not a tank-pressure scale. Red at
    # the left, widening clear ends, with a tiny bottle pictogram above.
    for i in range(8):
        t = np.deg2rad(np.linspace(-116.-i*16.-1.8, -132.-i*16.+1.8, 8))
        paint(k, AIR, np.stack([np.sin(t), np.cos(t)], -1)*13.03, 2.42,
              DANGER if i < 2 else AMBER if i == 2 else AQUA)
    for a in [-116., -180., -244.]:
        k.pad(AIR+radial(a)*10.15-.93*Y, [1.73, .26, .65], .08, BONE, [0., a, 0.])
    p = AIR+4.74*Z-.92*Y+.15*X
    k.pad(p+.32*X, [4.09, .27, 2.52], .13, TICK)
    k.button(p-1.42*X-.09*Y, Y, 1.25, .261, TICK)
    k.pad(p-2.79*X, [1.08, .285, .93], .12, TICK)
    k.pad(p-3.57*X, [.66, .32, 1.98], .118, TICK)
    k.pad(p+.66*X+.153*Y, [.59, .079, 2.52], .031, INK)
    k.marking = False
    for h in [DEPTH, AIR]:
        k.button(h-Y, Y, 1.41, .987, GUN)


def pointer(lib, large):
    k = Bench()
    k.marking = True
    # Narrow shaft, relieved dark shoulder, enamel dart and a short tail.
    def blade(outline, col, base, top):
        r, w = np.array(outline).T
        q = -r[:, None, None]*X+w[:, None, None]*np.array([-1., 1.])[:, None]*Z
        for y, side in [(base, -1), (top, 1)]:
            t = mesh.grid(len(q), 2)
            k.add(q+y*Y, t if side == 1 else t[:, [0, 2, 1]], col, q[..., [0, 2]]*.023)
        outline = np.vstack([q[:, 0], q[::-1, 1], q[0, 0]])
        p = outline[:, None]+np.array([base, top])[:, None]*Y
        k.add(p, mesh.grid(len(p), 2), col, p[..., :2]*.019)
    if large:
        blade([(-4.15, .81), (-3.83, 1.06), (-2.77, 1.05), (-1., .62), (9., .82),
               (18., .65), (18.2, 1.48), (23.54, .093)], SEAL, 0., .33)
        blade([(-2., .45), (8., .64), (18.45, .49), (18.6, 1.21), (23.33, .054)], AMBER, .31, .534)
        blade([(18.96, .89), (22.68, .067)], BONE, .51, .64)
    else:
        blade([(-1.95, .76), (8.82, 1.09), (12.52, .064)], SEAL, 0., .34)
        blade([(0., .73), (8.8, .83), (12.23, .03)], BONE, .32, .56)
        blade([(1.28, .34), (7.82, .35)], AQUA, .52, .65)
    k.marking = False
    r = 2.11 if large else 1.68
    k.button([0., .06, 0.], Y, r, .81, GUN)
    k.button([0., .77, 0.], Y, r*.73, .47, BRASS)
    k.button([0., 1.18, 0.], Y, r*.41, .32, EDGE)
    k.button([0., 1.47, 0.], Y, r*.17, .11, SEAL)
    k.finish(lib, 'Needle' if large else 'Air')


def flashlight(k):
    # Twin cradles formed into the boot, steel clips over a rubber liner.
    o = LIGHT+8.*Z
    for z in [-66., -42.]:
        c = o+z*Z
        k.pad(c+[10.4, 4.7, 0.], [14.2, 13.7, 8.6], 2.97, BOOT, [0., 0., 23.], 3)
        k.pad(c+[12.5, 6.7, 0.], [9., 7.65, 9.16], 1.85, GUN, [0., 0., 16.], 3)
        k.spin(c, Z, [(-4.3, 8.56), (-4., 9.91), (-3.4, 10.36), (3.4, 10.36),
                      (4., 9.91), (4.3, 8.56)], BOOT)
        k.spin(c, Z, [(-2.61, 10.16), (-2.44, 10.61), (-1.88, 10.72),
                      (1.88, 10.72), (2.44, 10.61), (2.61, 10.16)], GUN)
        k.pad(c+[8.53, 9.51, 0.], [8.52, 4.2, 5.3], 1.15, RIM, [0., 0., -17.], 3)
        k.button(c+[8.97, 11.23, 0.], Y, 2.18, .89, GUN)
        k.button(c+[8.97, 11.94, 0.], Y, 1.68, .87, EDGE)
        k.pad(c+[8.97, 12.82, 0.], [.52, .12, 2.41], .047, SEAL, [0., z*1.1, 0.])
    k.spin(o, Z, [(-90.7, .01), (-90.7, 7.81), (-90.5, 8.53), (-89.4, 9.23),
                  (-82.2, 9.23), (-81.45, 8.77), (-81., 8.44), (-80.6, 8.83),
                  (-79., 8.97), (-36., 8.97), (-34., 9.1), (-30.3, 10.8),
                  (-28.1, 11.36), (-15.3, 11.36), (-14.6, 11.), (-14.5, 9.17),
                  (-21.6, 8.92), (-21.6, .01)], LACQUER, 96)
    k.spin(o, Z, [(-89.5, 8.89), (-88.4, 9.53), (-83.36, 9.53), (-82.55, 8.95)], GUN, 128, .029)
    k.spin(o, Z, [(-91.03, .01), (-91.03, 6.22), (-90.63, 6.65)], BOOT)
    for z in [-80.85, -78.3, -34.42, -31.23, -29.28]:
        r = 9.28 if z < -33. else 11.32
        k.spin(o+z*Z, Z, [(-.72, r-.68), (-.52, r), (.37, r), (.55, r-.58)],
               AMBER if z == -78.3 else RIM)
    # Knurled lamp head and wide lip protecting the recessed glass.
    k.spin(o, Z, [(-27.6, 11.14), (-26.5, 11.7), (-19.4, 11.7), (-18.7, 11.09)], GUN, 144, .021)
    k.spin(o, Z, [(-18., 11.1), (-17.7, 11.54), (-16., 11.54), (-15.6, 11.03)], AMBER, 96)
    k.spin(o, Z, [(-15.31, 10.8), (-15., 11.22), (-11.55, 11.22), (-10.88, 10.9),
                  (-10.41, 10.35), (-10.41, 9.21), (-10.77, 8.91), (-12.3, 8.9)], RIM, 96)
    k.spin(o, Z, [(-11.1, 9.1), (-11.25, 8.72), (-12.23, 8.48), (-12.33, 7.61)], SEAL)
    # Cold anti-reflection coating tight to the seal. The inactive die sits
    # deep in a fluted reflector; the optic is opaque, not a luminous disc.
    k.spin(o, Z, [(-12.26, 8.56), (-11.99, 8.28), (-12.03, 7.98), (-12.68, 7.84)],
           ('54919b', .128, .56, .033), 96)
    k.spin(o, Z, [(-12.23, 8.13), (-12.77, 7.81), (-14.8, 7.32), (-16.26, 6.53),
                  (-17.74, 5.21), (-18.67, 3.96), (-18.85, 3.24), (-18.85, .01)],
           ('778991', .152, .86, .057), 96, .013)
    k.spin(o, Z, [(-18.91, 3.62), (-18.52, 3.38), (-18.24, 2.79), (-18.26, 2.27)], GUN)
    k.button(o-18.75*Z, Z, 2.43, .74, ('8d875d', .18, .41, .05))
    # A small central collimator rises from the recess toward the window.
    k.spin(o, Z, [(-18.14, 1.37), (-17.72, 1.53), (-14.4, 2.71), (-13.48, 2.93),
                  (-13.21, 2.91), (-12.87, 2.57), (-12.54, 1.94), (-12.33, 1.28),
                  (-12.23, .62), (-12.2, .01)], ('899c94', .125, .38, .025), 48)
    # A glove-sized, ribbed slide in its track between the clips.
    k.pad(o+[0., 8.72, -54.], [10., 3.1, 15.92], 1.48, SEAL, n=3)
    k.pad(o+[0., 10.13, -54.], [8.14, 1.07, 14.15], .52, RIM, n=3)
    k.pad(o+[0., 10.76, -55.82], [7.6, 3.27, 9.83], 1.3, DANGER, n=3)
    for z in [-58.6, -56.67, -54.74, -52.81]:
        k.pad(o+[0., 12.38, z], [5.87, .78, 1.02], .31, ('cf4f28', .5, .06, .48))
    k.pad(o+[0., 10.73, -49.], [4.27, .23, .95], .096, SEAL)


def build(lib):
    shaders = Path(__file__).parent/'shaders'
    lib.material('M_DepthEnamel',
                 block('Bead blast and rubber', (shaders/'metal.hlsl').read_text(encoding='ascii'),
                       'Albedo Nrm Rough Spec Metal', TUV='UV', Finish='UV1', Tone='Vertex',
                       Weave='Alpha', Grain='T_Patch', Cloth='T_StrideNormal'),
                 block('Charged markings', (shaders/'enamel.hlsl').read_text(encoding='ascii'),
                       'Glow', Finish='UV1', Tone='Vertex'))
    k = Bench()
    strap(k)
    housing(k)
    flashlight(k)
    dial(k)
    k.finish(lib, 'Body')
    pointer(lib, True)
    pointer(lib, False)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: reefclock.py OUTPUT')
    lib = Assets(sys.argv[1])
    build(lib)
    lib.commit()
