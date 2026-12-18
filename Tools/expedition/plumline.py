"""Survey station 26. The can pivots at still water, the foot at the bed.

Local +Z is up. Attachment points below are metres; the metalwork is laid
out in millimetres. The open line runs from 0 to +1 m, including the lay.
The little lead hangs down from its wire, independent of the station.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay
from assets import Assets, mesh
from hardware import basis, srgb

FLOAT_EYE = (0., 0., -.410)
STONE_EYE = (0., 0., .390)
LEAD_EYE = (0., 0., 0.)
X, Y, Z = np.eye(3)
TAU = np.pi*2

# sRGB, roughness, metallic, salt / fibre exposure
RED = ('d96631', .57, .04, .63)
RUSSET = ('ae4b29', .63, .03, .69)
CHALK = ('e6ddc4', .59, .02, .54)
INK = ('192829', .64, .02, .27)
TAPE = ('1a2222', .57, .04, .43)
BOOT = ('353e3b', .72, .03, .68)
TREAD = ('262e2e', .66, .02, .58)
IRON = ('525954', .58, .62, .72)
RIM = ('b8b7a7', .33, .77, .44)
ZINC = ('848c87', .44, .68, .59)
PATINA = ('607670', .58, .42, .69)
BRASS = ('b39259', .41, .74, .59)
COPPER = ('c57f53', .37, .75, .58)
LEAD = ('666c70', .59, .58, .67)
SCOUR = ('969993', .46, .71, .58)
STONE = ('827b68', .89, .01, .76)
HAWSER = ('b7ae84', .76, .01, .94)
SEIZING = ('4c7672', .73, .02, .96)


def length(a):
    return np.linalg.norm(a, axis=-1)


def finish(p, material):
    """Different processes stain the different parts of the same assembly."""
    colour, rough, metal, age = material
    x, y, z = p.T
    a = np.arctan2(y, x)
    # Correlated wear: salt on lips, fouling around the waterline, and a
    # few thin trails of copper oxide running down from the inlays.
    noise = np.sin(x*.117+y*.077+np.sin(.091*z))*np.cos(y*.14+z*.213)
    fine = np.sin(x*5.79-z*4.29+np.cos(y*7.8))
    c = np.tile(np.r_[srgb(colour), rough], (len(p), 1))
    c[:, :3] *= (1+.075*noise+.04*fine)[:, None]
    aux = np.tile([metal, age], (len(p), 1))

    def stain(shade, strength, metallic=.05):
        f = np.clip(strength, 0., 1.)[:, None]
        c[:, :3] += (srgb(shade)-c[:, :3])*f
        aux[:, :1] += (metallic-aux[:, :1])*f

    if material in (RED, RUSSET, CHALK, INK, BOOT, TREAD, TAPE):
        # Bleaching just above the old tide mark and chalking on shoulders.
        bloom = np.exp(-((z-36+9*noise+7*np.sin(5*a))/15)**2)
        stain('978766', .35*bloom*(1+.75*fine))
        if material in (RED, RUSSET, CHALK, INK):
            scour = np.sin(a*7+z*.006)*np.sin(z*.92+1.6*np.cos(a*4))
            stain('d8c29a', (.13 if material == INK else .36)*np.maximum(0., scour+.29*fine-.68))
            if material == RED:
                stain('f5b278', .1+.11*noise+.12*np.sin(3*a+z*.04))
                stain('773e2e', .33*np.exp(-((z-159)/11)**2))
        else:
            stain('636947', .29*(1+noise)*np.clip((27-z)/52, 0., 1.))
    elif material in (LEAD, SCOUR):
        runs = np.zeros(len(a))
        for start, depth, phase in [(-62, 53, 1.5), (-95, 74, .3)]:
            drips = np.maximum(0., np.cos(11*a+phase+.012*z))**8
            runs += drips*(.6+.34*np.sin(5*a+phase))*np.clip(1-(start-z)/depth, 0., 1.)*(z<start)
        stain('497465', runs*(1.1+.28*fine), .33)
        stain('87593e', np.maximum(0., np.cos(7*a+.024*z))**10*
              np.clip(1.-np.abs(z+102)/49, 0., 1.)*(.46+.28*noise), .31)
        stain('b7afa0', .42*np.maximum(0., noise+fine*.56-.56), .25)
    elif material == STONE:
        c[:, :3] *= (.94+.24*noise+.14*fine)[:, None]
        stain('434b37', .67*np.clip((73+28*noise-z)/87, 0., 1.))
        stain('804329', .72*np.exp(-((np.abs(y)-59)**2+x*x)/1050))
        stain('c4b799', .57*np.maximum(0., fine+noise*.42-.72))
    elif material in (IRON, ZINC, BRASS, COPPER):
        stain('80472b' if material in (IRON, ZINC) else '46776c',
              np.maximum(0., noise+.56*fine-.62)*(.81 if material == IRON else .48), .19)
    return c, aux


class Bench:
    def __init__(self):
        self.parts = []
        self.count = 0

    def add(self, p, t, uv, mat, n=None, value=1.):
        p = np.reshape(p, (-1, 3))
        c, aux = finish(p, mat)
        c[:, :3] *= np.reshape(value, (-1, 1))
        if n is None:
            # Equal face weights prevent long flanks from flattening bevels.
            # Resolve the shared normal across chart seams, not across caps.
            f = p[t]
            normal = mesh.unit(np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0]))
            q, back = np.unique(np.round(p, 6), axis=0, return_inverse=True)
            n = mesh.unit(mesh.accum(len(q), back[t], normal))[back]
        self.parts.append((p, t+self.count, np.reshape(uv, (-1, 2))*.012,
                           aux, c, np.reshape(n, (-1, 3))))
        self.count += len(p)

    def write(self, lib, name):
        p, t, uv, aux, c, n = [np.vstack(items) for items in zip(*self.parts)]
        lib.add('SM_Sounding'+name, 'M_SurveyMetal', p*.001, t, uv, aux, c, n,
                nanite=False, collision=False)

    def cap(self, ring, mat, upper):
        p = np.vstack((ring[:-1], np.mean(ring[:-1], axis=0)))
        k = np.arange(len(p)-1)
        t = np.stack((k, (k+1)%len(k), np.full_like(k, len(k))), axis=1)
        a, b = p[0]-p[-1], p[len(k)//4]-p[-1]
        uv = (p-p[-1])@basis(np.cross(a, b))[:2].T
        self.add(p, t if upper else t[:, ::-1], uv, mat)

    def spin(self, profile, mat, steps=48, origin=(0, 0, 0), axis=Z,
             ends=(True, True), mould=None):
        """A turned section, including horizontal lands. No collapsed poles."""
        h, r = np.asarray(profile, float).T
        s = np.r_[0., length(np.diff(profile, axis=0)).cumsum()]
        a, z = np.meshgrid(np.linspace(0, TAU, steps+1), h)
        radius = r[:, None]
        if mould is not None:
            radius, z = mould(a, radius, z)
        p = np.stack((radius*np.cos(a), radius*np.sin(a), z), axis=2)@basis(axis)+origin
        uv = np.stack((a*r.max(), np.broadcast_to(s[:, None], a.shape)), axis=2)
        self.add(p, mesh.grid(*z.shape)[:, ::-1], uv, mat)
        for side, cap in enumerate(ends):
            if cap:
                self.cap(p[-side], mat, side)

    def bolt(self, a, b, r, mat, sides=18):
        d = np.subtract(b, a)
        h = length(d)
        f = min(.145*r, .24*h)
        self.spin([(0, r-f), (f, r), (h-f, r), (h, r-f)], mat, sides, a, d)

    def bend(self, points, radius, mat, sides=12, detail=4, laid=False):
        """Bend wire or cord with transported cross-sections."""
        u = np.r_[0., length(np.diff(points, axis=0)).cumsum()]
        path = CubicSpline(u, points, bc_type='natural')
        t = np.r_[np.linspace(u[:-1], u[1:], detail, endpoint=False).T.ravel(), u[-1]]
        p = path(t)
        tangent = mesh.unit(path(t, 1))
        v = [basis(tangent[0])[0]]
        for d in tangent[1:]:
            b = v[-1]-d*np.dot(v[-1], d)
            v.append(b/length(b))
        v = np.asarray(v)
        w = np.cross(tangent, v)
        a, s = np.meshgrid(np.linspace(0, TAU, sides+1), t)
        n = v[:, None]*np.cos(a[..., None])+w[:, None]*np.sin(a[..., None])
        lay = a-TAU*s/125
        ridge = np.cos(3*lay)
        r = radius+(.65*ridge-.15*np.cos(6*lay) if laid else np.zeros_like(s))
        shell = p[:, None]+r[..., None]*n
        self.add(shell, mesh.grid(*a.shape)[:, ::-1], np.stack((a*radius, s), axis=2), mat,
                 None if laid else n, .83+.17*ridge if laid else 1.)
        if laid:
            c = self.parts[-1][4].reshape(*s.shape, 4)
            trace = np.clip((np.cos(lay)-.927)*11., 0., 1.)[..., None]
            c[:, :, :3] += (srgb('3d615d')-c[:, :, :3])*trace
        self.cap(shell[0], mat, False)
        self.cap(shell[-1], mat, True)


# Hand-painted outlines in arc distance and height. The third contour cuts
# the counter out of the six. Paint shares the actual hull, not a second skin.
FIGURES = [
    [(-144, 60), (-137, 83), (-119, 102), (-94, 111), (-63, 109), (-39, 101),
     (-20, 84), (-13, 61), (-15, 42), (-21, 26), (-36, 5), (-59, -17),
     (-83, -40), (-99, -61), (-102, -69), (-62, -68), (-13, -65), (-11, -101),
     (-59, -103), (-112, -103), (-148, -106), (-147, -85), (-141, -62),
     (-133, -46), (-117, -25), (-92, -1), (-65, 26), (-55, 42), (-52, 56),
     (-57, 69), (-70, 77), (-86, 78), (-99, 73), (-107, 64), (-111, 51)],
    [(145, 71), (113, 56), (104, 71), (92, 78), (75, 76), (61, 65), (52, 46),
     (47, 15), (59, 24), (78, 31), (99, 31), (123, 21), (140, 2), (149, -24),
     (148, -51), (141, -73), (125, -94), (102, -105), (76, -108), (51, -102),
     (32, -88), (18, -67), (10, -33), (9, 6), (14, 43), (24, 73), (39, 93),
     (60, 106), (86, 111), (109, 108), (130, 97)],
    [(49, -34), (52, -52), (61, -67), (74, -75), (90, -74), (103, -65),
     (110, -48), (110, -29), (105, -17), (96, -7), (84, -3), (68, -5), (56, -16)]]


def register(k, steps):
    # Subdivide short brush edges until each is an actual edge in the
    # triangulation. Sharing positions prevents z fighting even at the helm.
    radius, height = 156., 314.
    width = TAU*radius
    rng = np.random.default_rng(26)
    row = np.linspace(0., width, steps+1)
    anchors = [[x, z] for x in row for z in (0., height)]
    anchors += [[x, z] for x in (0., width) for z in np.linspace(0., height, 37)[1:-1]]
    marks = []
    for side in (-1, 1):
        for contour in FIGURES:
            curve = np.array(contour, float)
            curve = np.vstack([np.linspace(a, b, int(np.ceil(length(a-b)/5)), endpoint=False)
                               for a, b in zip(curve, np.roll(curve, -1, axis=0))])
            curve += rng.uniform(-.92, .92, curve.shape)
            curve[:, 0] = width*(.5+.25*side)-curve[:, 0]+.035*curve[:, 1]
            curve[:, 1] += .5*height+side*2+2*np.sin(curve[:, 0]*.026)
            marks.append(curve)
    x, z = np.meshgrid(row[1:-1], np.linspace(0., height, 37)[1:-1])
    grid = np.column_stack((x.ravel(), z.ravel()))+rng.uniform(-1.6, 1.6, (x.size, 2))
    from scipy.spatial import cKDTree
    grid = grid[cKDTree(np.vstack(marks)).query(grid)[0]>2.5]
    base = np.vstack((anchors, grid))
    for _ in range(10):
        p = np.vstack([base]+marks)
        faces = Delaunay(p).simplices
        edges = {tuple(sorted(e)) for e in np.vstack((faces[:, :2], faces[:, 1:], faces[:, ::2]))}
        pos = len(base)
        finished = True
        for i, curve in enumerate(marks):
            ids = np.arange(pos, pos+len(curve))
            split = [j for j, pair in enumerate(zip(ids, np.roll(ids, -1))) if tuple(sorted(pair)) not in edges]
            if split:
                mid = .5*(curve+np.roll(curve, -1, axis=0))
                marks[i] = np.insert(curve, np.array(split)+1, mid[split], axis=0)
                finished = False
            pos += len(curve)
        if finished:
            break
    else:
        raise ValueError('Unresolved brush contour')
    x, z = p[faces].mean(axis=1).T
    ink = np.zeros(len(faces), bool)
    for curve in marks:
        for (u, v), (s, h) in zip(curve, np.roll(curve, -1, axis=0)):
            if v != h:
                ink ^= ((v>z) != (h>z)) & (x < u+(z-v)*(s-u)/(h-v))
    for subset, mat in [(ink, INK), (~ink, CHALK)]:
        ids, t = np.unique(faces[subset], return_inverse=True)
        a = p[ids, 0]/radius+np.pi*.5
        n = np.column_stack((np.cos(a), np.sin(a), np.zeros_like(a)))
        k.add(n*radius+(300+p[ids, 1:])*Z, t.reshape(-1, 3), p[ids], mat, n)


def rope(k):
    """Eight full lays per metre; identical cross-section at either cut."""
    a, z = np.meshgrid(np.arange(24)*TAU/24, np.linspace(0., 1., 193))
    theta = a+TAU*8*z
    r = 9.18+.8*np.cos(3*a)-.19*np.cos(6*a)
    dr = -2.4*np.sin(3*a)+1.14*np.sin(6*a)
    p = np.stack((r*np.cos(theta), r*np.sin(theta), 1000*z), axis=2)
    n = np.stack((r*np.cos(theta)+dr*np.sin(theta), r*np.sin(theta)-dr*np.cos(theta),
                  r*dr*TAU*.008), axis=2)
    row = np.arange(a.size).reshape(a.shape)
    t = np.column_stack((row[:-1].ravel(), np.roll(row, -1, axis=1)[:-1].ravel(),
                         np.roll(row, -1, axis=1)[1:].ravel(), row[1:].ravel()))
    t = t[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    # Planar UV projection along a shallow bias gives a continuous chart at
    # every axial station, even where the darker tracer turns out of view.
    uv = np.stack((10*np.sin(a+.077), z*1000), axis=2)
    k.add(p, t, uv, HAWSER, n, .83+.17*np.cos(3*a))
    c = k.parts[-1][4].reshape(*a.shape, 4)
    c[:, 1, :3] = srgb('3d615d')
    c[-1] = c[0]


def splice(k, end, sign):
    """Rope eye in XZ. The line end is buried 12 mm inside the whipping."""
    def at(x, d):
        return [x, 0., end-sign*d]
    path = [(0, 1), (0, 26), (-5, 58), (-14, 80), (-22, 101), (-20, 114),
            (-12, 123), (0, 126), (12, 123), (20, 114), (22, 101), (15, 79),
            (11, 60), (14, 40), (15, 24)]
    k.bend([at(x, d) for x, d in path], 9.1, HAWSER, 24, 6, laid=True)
    for i in range(8):
        d = 13+i*5
        mid = max(0., 7-abs(d-31)*.39)
        k.spin([(-2.8, 10.1), (0, 11.3), (2.8, 10.1)], SEIZING if i not in (2, 3) else HAWSER,
               20, at(mid, d), Z, mould=lambda a, r, z: (r*(1+(.09+mid*.072)*np.cos(a)**2), z))
    k.spin([(0, 12), (4, 13), (11, 12.5), (15, 11.8)], SEIZING, 24, at(0, -4), -sign*Z)


def float_body(k):
    steps = 112
    k.spin([(-215, 43), (-208, 54), (-184, 71), (-168, 115), (-149, 177),
            (-125, 219), (-99, 242), (-71, 253), (-29, 258), (-17, 256),
            (-13, 247), (-7, 247), (-2, 257), (21, 258), (31, 257), (35, 249),
            (40, 249), (44, 257), (53, 256), (78, 249), (102, 235), (126, 207),
            (140, 182), (144, 163)], BOOT, steps, ends=(True, False))
    k.spin([(144, 163), (147, 176), (151, 185), (159, 188), (174, 187), (185, 184),
            (192, 180), (215, 164), (231, 159), (249, 156), (261, 156)], RED, steps, ends=(False, False))
    k.spin([(261, 156), (263, 159), (266, 160), (295, 160), (298, 159), (300, 156)],
           TAPE, steps, ends=(False, False))
    register(k, steps)
    k.spin([(614, 156), (616, 159), (619, 160), (651, 160), (655, 159), (657, 156)],
           TAPE, steps, ends=(False, False))
    k.spin([(657, 156), (673, 156), (681, 157), (687, 160), (697, 160), (707, 156),
            (720, 144), (731, 124), (737, 99), (738, 87), (736, 84), (736, 51)],
           RED, steps, ends=(False, True))
    k.spin([(732, 60), (740, 61), (744, 59), (745, 55)], TREAD, 54)
    k.spin([(741, 53), (746, 55), (751, 54), (754, 51)], ZINC, 54)
    k.bend([(0, y, z) for y, z in [(-34, 747), (-34, 781), (-32, 800), (-20, 814),
                                     (0, 820), (20, 814), (32, 800), (34, 781), (34, 747)]], 8.5, RIM, 16)
    for s in (-1, 1):
        k.bolt(33*s*X+751*Z, 33*s*X+762*Z, 8, BRASS, 6)
        k.bolt(34*s*Y+749*Z, 34*s*Y+760*Z, 12, IRON)
    # Cast lug and cross-pinned clevis. Its bow seats inside the rope eye.
    k.bolt(-225*Z, -205*Z, 43, IRON, 36)
    k.bolt(-259*Z, -219*Z, 20, ZINC, 28)
    k.bend([(0, y, z) for y, z in [(-29, -241), (-29, -268), (-25, -288), (-14, -298),
                                     (0, -302), (14, -298), (25, -288), (29, -268), (29, -241)]],
           9.5, ZINC, 16)
    for s in (-1, 1):
        k.bolt(s*21*Y-244*Z, s*39*Y-244*Z, 15, IRON, 22)
    k.bolt(-45*Y-244*Z, 51*Y-244*Z, 8.3, RIM)
    k.bolt(-49*Y-244*Z, -39*Y-244*Z, 12.5, BRASS, 6)
    # A retaining washer and split pin: crown through the cross-drilling,
    # legs splayed at different lengths so the keeper cannot back out.
    k.bolt(38.5*Y-244*Z, 42*Y-244*Z, 12.5, RIM, 28)
    k.bend([(-5, 46, -266), (-1.6, 46, -254), (-1.6, 46, -235), (-4, 46, -230),
            (-3, 46, -227), (0, 46, -226), (3, 46, -227), (4, 46, -230),
            (1.6, 46, -235), (1.6, 46, -254), (8, 46, -260)], 1.49, BRASS, 10)
    for sign in (-1, 1):
        k.bolt(sign*18*Y-244*Z, sign*21.6*Y-244*Z, 12.5, PATINA, 24)
    splice(k, FLOAT_EYE[2]*1000, -1)


def snap(k):
    # A pear-shaped snap with a hinged, sleeved gate. Lashing returns over
    # the lifting eye instead of disappearing into the painted shell.
    path = [(17, 766), (20, 780), (13, 790), (0, 794), (-13, 789), (-18, 778),
            (-17, 759), (-15, 733), (-8, 723), (2, 721), (13, 726), (16, 736)]
    k.bend([(x, 170, z-76) for x, z in path], 4.2, RIM, 12)
    a = np.array([16., 170., 658.]); b = np.array([17., 170., 692.])
    k.bolt(a, b, 3.65, ZINC)
    k.bolt(a+11*Z, b-2*Z, 5.85, BRASS)
    k.bolt(a-5.3*Y, a+5.3*Y, 2.45, IRON)
    # The joint is under the serving. The two eyes pass around the upright
    # and through the snap in different planes.
    k.bend([(4.3, 93, 756), (6, 69, 765), (13, 39, 777), (10, 26, 781),
            (0, 21, 782), (-10, 26, 781), (-13, 39, 777), (-6, 69, 765),
            (-4.2, 92, 756), (-4, 119, 747), (-4, 146, 738), (-3, 171, 727),
            (-1, 179, 718), (1, 175, 710), (3, 165, 710), (4, 156, 722),
            (4, 134, 739), (4, 105, 751), (4.1, 91, 756)], 4.15, SEIZING, 12, 4)
    t = np.linspace(0, TAU*7, 99)
    k.bend(np.stack((9*np.cos(t), 79+t*.57+2*np.sin(t),
                     761-t*.212+5.35*np.sin(t)), axis=1), 1.82, HAWSER, 8, 2)


def stone(k):
    def cast(a, r, z):
        # Rough octagonal formwork, knocked off along two arrises.
        face = np.cos(np.pi/8)/np.cos((a+np.pi/8)%(TAU/8)-np.pi/8)
        dent = np.maximum(0., np.cos(3*a+.62))**26*np.exp(-((z-132)/28)**2)
        chip = np.sin(21*a+z*.13)*1.6+np.sin(34*a-z*.27)*1.15
        return r*face+chip-13*dent, z+chip*.62
    profile = [(-21, 245), (-10, 256), (6, 259), (23, 259), (35, 257), (44, 249),
               (62, 242), (80, 234), (100, 226), (121, 218), (136, 211), (146, 196),
               (150, 178), (150, 155), (150, 131), (150, 109), (150, 92), (150, 73),
               (150, 55), (150, 40), (150, 27)]
    k.spin(profile, STONE, 112, mould=cast)
    for s in (-1, 1):
        k.spin([(-184, 2), (-143, 17), (-22, 20), (3, 22)], IRON, 20, s*132*X)
        k.bolt(s*54*Y+143*Z, s*54*Y+157*Z, 25, IRON, 32)
    k.bend([(0, y, z) for y, z in [(-54, 144), (-54, 214), (-51, 238), (-42, 259),
            (-22, 278), (0, 283.5), (22, 278), (42, 259), (51, 238), (54, 214), (54, 144)]],
           11, IRON, 18)
    splice(k, STONE_EYE[2]*1000, 1)


def lead(k):
    n = 80
    k.spin([(-221, 1.2), (-219, 3), (-203, 7.7), (-199, 8.5)], SCOUR, n, ends=(True, False))
    k.spin([(-199, 8.5), (-189, 12), (-172, 17), (-155, 21), (-138, 24), (-122, 26),
            (-111, 26.7), (-105, 26.8), (-100, 26.8), (-98, 26.3), (-97, 25.3)], LEAD, n, ends=(False, False))
    for h in (-97, -64):
        k.spin([(h, 25.3), (h+.8, 25.8), (h+3.4, 25.8), (h+4, 25.3)], COPPER, n, ends=(False, False))
    k.spin([(-93, 25.3), (-92, 26.3), (-91, 26.8), (-85, 26.8), (-80, 26.8),
            (-74, 26.8), (-70, 26.8), (-66, 26.3), (-64, 25.3)], LEAD, n, ends=(False, False))
    k.spin([(-60, 25.3), (-59, 26.3), (-58, 26.8), (-53, 26.6), (-48, 25.6), (-44, 24),
            (-41, 21), (-39, 17), (-38, 14), (-38, 9)], LEAD, n, ends=(False, True))
    k.bend([(0, y, z) for y, z in [(-10, -42), (-10, -25), (-11, -13), (-8, -5),
            (0, -2.2), (8, -5), (11, -13), (10, -25), (10, -42)]], 2.2, ZINC, 12)
    for s in (-1, 1):
        k.bolt(10*s*Y-40*Z, 10*s*Y-35*Z, 4, PATINA)


def build(lib):
    for part, recipes in [('Float', (float_body, snap)), ('Stone', (stone,)),
                          ('Rope', (rope,)), ('Lead', (lead,))]:
        bench = Bench()
        for recipe in recipes:
            recipe(bench)
        bench.write(lib, part)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    library = Assets(out)
    build(library)
    library.commit()
