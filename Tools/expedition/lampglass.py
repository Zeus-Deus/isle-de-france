"""Compact survey light and diagonal power grip. Work in millimetres.

Light: +X forward, +Z slider, origin at the centre of the rubber barrel.
Hand: right-space wrist, +Z distal, +X palmar, -Y thumb. Reflect Y once
and rotate (pitch 0, yaw -90, roll 14) about the seat (34, 0, 71).
Roll the entire light 39 degrees to present the slider to the eye.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets, block, mesh
from hardware import srgb
from hand import unit
import coxswain


# sRGB, roughness, metallic, salt exposure
RUBBER = ('282e30', .62, .025, .24)
SEAL = ('13181a', .54, .02, .16)
EDGE = ('b5b4a6', .29, .79, .17)
GUN = ('3d484b', .36, .72, .24)
LAGOON = ('236568', .34, .68, .28)
AMBER = ('ee9628', .43, .14, .26)
MIRROR = ('a4bcc2', .19, .79, .044)
GLASS = ('366a76', .14, .33, .016)


def bore(x, y, z):
    # The upper contact line rises to the index. The small allowance is
    # for the polygonal skin between the compressed sample points.
    a = np.radians(14.)
    return np.hypot(x-34., y*np.sin(a)+(z-71.)*np.cos(a))-16.47


CURL = np.array([
    [[2., -27., 89.], [41., -31.4, 109.], [56.2, -30.1, 89.1], [54., -28.4, 66.4]],
    [[0., -6.6, 90.5], [46.7, -8., 101.1], [59.8, -8., 75.8], [49.5, -7.1, 53.6]],
    [[3., 14., 85.], [46.5, 15., 94.4], [58.6, 14., 71.9], [49.8, 12.2, 50.8]],
    [[7., 31., 77.], [43.5, 35.2, 90.1], [55.3, 33.7, 72.2], [54.6, 28.9, 54.5]],
    [[11., -20., 26.], [33., -35.6, 36.8], [58., -33., 41.], [73., -7., 55.]]])


class Case:
    def __init__(self):
        self.parts = []

    def loft(self, p, colours, uv, capped=True):
        # Closed rings with a split UV meridian. Average *unit* face
        # normals at the seam as well as over the small turned chamfers.
        rows, n = p.shape[:2]
        v = np.concatenate((p, p[:, :1]), axis=1).reshape(-1, 3)
        t = mesh.grid(rows, n+1)[:, [0, 2, 1]]
        chart = uv.reshape(-1, 2)
        finish = np.concatenate((colours, colours[:, :1]), axis=1).reshape(-1, 6)
        ix = (np.arange(n+1) % n + n*np.arange(rows)[:, None]).ravel()
        if capped:
            j = np.arange(n)
            start, end = len(v), len(v)+1
            a = (rows-1)*(n+1)+j
            t = np.vstack((t, np.c_[j+1, j, j*0+start], np.c_[a, a+1, j*0+end]))
            v = np.vstack((v, p[[0, -1]].mean(axis=1)))
            finish = np.vstack((finish, colours[[0, -1], 0]))
            chart = np.vstack((chart, uv[0].mean(0)-[0., .02], uv[-1].mean(0)+[0., .02]))
            ix = np.r_[ix, rows*n, rows*n+1]
        else:
            ix[-n-1:] = ix[:n+1]
        a, b, c = v[t].transpose(1, 0, 2)
        normal = unit(mesh.accum(ix.max()+1, ix[t], unit(np.cross(b-a, c-a))))[ix]
        self.parts.append((v, t, normal, chart, finish))

    def write(self, lib):
        points, faces, normals, charts, finish = zip(*self.parts)
        offsets = np.cumsum([0]+[len(q) for q in points[:-1]])
        v = np.vstack(points)
        f = np.vstack([t+i for i, t in zip(offsets, faces)])
        dye = np.vstack(finish)
        lib.add('SM_DiverTorch', 'M_SurveyMetal', v*.001, f, n=np.vstack(normals),
                uv=np.vstack(charts), c=dye[:, :4], uv1=dye[:, 4:])


def paint(recipe):
    return np.r_[srgb(recipe[0]), recipe[1:]]


def shell(k):
    rings = []

    def turn(recipe, *profile):
        for x, radius in profile:
            rings.append((x, radius, paint(recipe)))

    # Rubber foot with recessed alloy back and scallops for wet hands.
    turn(GUN, (-70.4, 4.), (-70.4, 10.1), (-70.7, 10.7))
    turn(EDGE, (-70.95, 10.92), (-71., 11.6))
    turn(SEAL, (-70.9, 12.), (-70.7, 12.35), (-70.7, 12.97))
    turn(RUBBER, (-71.7, 13.42), (-72., 14.14), (-72., 15.88),
         (-71.6, 16.8), (-70.83, 17.44), (-69.2, 17.65), (-66.5, 17.65),
         (-64., 17.65), (-61.3, 17.65), (-60.9, 17.31), (-60.5, 16.48))
    turn(SEAL, (-60.24, 16.27), (-59.68, 16.27))
    turn(GUN, (-59.42, 16.81), (-59., 17.01))
    turn(LAGOON, (-56.98, 17.01), (-56.7, 16.76))
    turn(SEAL, (-56.42, 16.02), (-55.64, 16.02))
    turn(EDGE, (-55.36, 16.51), (-54.93, 16.51))
    turn(GUN, (-54.74, 16.34), (-54., 16.34))
    turn(RUBBER, (-53.7, 16.86), (-53.2, 17.), (-51.9, 17.), (-51., 16.25))
    # Broad bearing lands between narrow water-shedding grooves.
    for x in np.linspace(-45., 45., 11):
        turn(RUBBER, (x-1.6, 16.25), (x-.9, 16.2), (x-.52, 15.94))
        turn(SEAL, (x, 15.79))
        turn(RUBBER, (x+.52, 15.94), (x+.9, 16.2), (x+1.6, 16.25))
    turn(RUBBER, (49., 16.25), (49.8, 16.6), (50.5, 17.45),
         (51., 17.58), (51.71, 17.58), (52., 17.12))
    turn(SEAL, (52.19, 16.75), (53.15, 16.75))
    turn(GUN, (53.5, 17.64), (53.91, 18.), (55., 18.1))
    turn(LAGOON, (55.3, 18.1), (64., 18.1), (71., 18.1), (73., 18.22),
         (75., 18.83), (77., 19.89), (79., 21.55), (81., 23.41), (82., 24.04))
    turn(GUN, (82.5, 24.2), (83.06, 24.22))
    turn(SEAL, (83.35, 23.92), (83.78, 23.92))
    turn(GUN, (84.14, 24.58), (84.58, 24.85))
    turn(EDGE, (85.17, 24.85))
    turn(LAGOON, (85.61, 24.71), (86., 24.71), (87., 24.71), (88., 24.71),
         (89., 24.71), (90., 24.71), (91., 24.71), (92., 24.71), (93., 24.71))
    turn(GUN, (93.64, 24.71), (94.1, 24.54))
    turn(SEAL, (94.32, 24.08), (95., 24.08))
    # Proud six-lobed drop guard. Dark gasket and polished retaining ring
    # surround a recessed, coated concentric optic. The shader is opaque:
    # expose the annular reflector and centre lens, not a second outer disc.
    turn(RUBBER, (95.49, 25.25), (96.5, 26.1), (97.68, 26.47),
         (99., 26.47), (101.5, 26.47), (103., 26.31), (104., 25.77),
         (104.5, 25.03), (104.5, 23.34), (104.27, 22.88), (103.86, 22.63),
         (101.6, 22.63), (101.24, 22.35))
    turn(GUN, (101.24, 22.12), (101.58, 21.87))
    turn(EDGE, (101.76, 21.49), (101.76, 20.86))
    turn(GUN, (101.51, 20.5), (100.85, 20.43))
    turn(SEAL, (100.59, 20.25), (100.59, 19.64), (100.09, 19.41), (99.43, 19.41))
    turn(GLASS, (99.32, 19.04), (99.47, 18.68))
    turn(('91c6c6', .137, .45, .012), (99.5, 18.36), (99.41, 18.14))
    turn(GUN, (98.91, 17.81))
    for i in range(3):
        x = 98.85-2.54*i
        r = 17.74-3.54*i
        turn(MIRROR, (x, r), (x-.66, r-1.22), (x-1.94, r-2.95))
        turn(('687f87', .184, .76, .07), (x-2.35, r-3.31))
        turn(('dde3d8', .18, .77, .05), (x-2.39, r-3.44))
    turn(SEAL, (91.16, 6.95), (91.36, 6.67), (93.17, 6.5))
    turn(EDGE, (93.54, 6.27), (93.54, 6.01))
    turn(GLASS, (93.63, 5.86), (95.24, 5.56), (96.59, 4.94),
         (97.62, 4.18), (98.35, 3.12))
    turn(('8fbabc', .135, .37, .02), (98.8, 1.94), (99., .95))
    n = 144
    x, r, dye = zip(*rings)
    t = np.arange(n)*2.*np.pi/n
    x = np.array(x)[:, None]
    r = np.array(r)[:, None]
    colours = np.repeat(np.array(dye)[:, None], n, axis=1)
    length = np.r_[0., np.cumsum(np.hypot(np.diff(x[:, 0]), np.diff(r[:, 0])))]
    uv = np.stack(np.meshgrid(np.linspace(0., 1.2, n+1), length*.011), axis=-1)
    # Grip fluting sits below the reference cylinder. A shallow hooked
    # chevron in the grooves leaves the flat lands at full diameter.
    grip = np.abs(x)<48.
    slide = grip*(.93*np.cos(4.*t)+.19*np.sin(8.*t))
    foot = (x < -60.7)*(r>17.)
    scallop = (.5+.5*np.cos(12.*t))**2
    shroud = (x>=101.6)*(r>=22.6)
    lobes = (.5+.5*np.cos(6.*t+.46))**2
    setback = .98*(1.-lobes)*shroud*np.clip((x-101.6)/1.9, 0., 1.)
    radius = r+foot*.86*scallop-.107*grip*(.5+.5*np.cos(20.*t))**3
    radius += .43*((x>=97.) & (r>=25.))*lobes
    p = np.stack(np.broadcast_arrays(x+slide-setback, radius*np.cos(t),
                                      radius*np.sin(t)), axis=-1)
    # Scuffed retrieval paint on the collar, rubbed alloy at the ends.
    streak = np.exp(-((x-89.5-1.7*np.sin(5*t))/1.86)**4-((t-.86)/.40)**6)
    skip = np.clip(.88+.37*np.sin(39.*t+2.*x)+.32*np.cos(17.*t-3.11*x), .03, 1.)
    colours += (paint(AMBER)-colours)*(np.minimum(1., streak**1.85*skip*1.36))[..., None]
    wear = np.maximum(0., np.sin(12.*t+.04*x)*np.sin(7.*t+.64*x))**6
    wear *= ((r>18.) & (x>78.) & (x<94.2)) | ((r>16.2) & (x< -54.) & (x> -60.))
    colours += (paint(EDGE)-colours)*(.23*wear)[..., None]
    colours[:, :, :3] *= (1.+.037*np.cos(11*t+.38*x)+.12*scallop*foot)[..., None]
    k.loft(p, colours, uv)


def key(k):
    # Rounded rectangular pads with a rolled upper lip and a root embedded
    # in the neighbouring member. Nest the slider between low guard rails.
    def pad(o, size, radius, recipe):
        x, y, z = o
        a, b, h = np.array(size)*.5
        bevel = min(.43*h, .57*radius)
        corners = np.arange(4)*np.pi*.5
        t = (corners[:, None]+np.linspace(0., np.pi*.5, 5)).ravel()
        sx = np.repeat([1., -1., -1., 1.], 5)
        sy = np.repeat([1., 1., -1., -1.], 5)
        zs = np.array([-h, -h+.38*bevel, -h+bevel, h-bevel, h-.30*bevel, h])
        r = radius-bevel*np.array([1., .21, 0., 0., .29, 1.])[:, None]
        p = np.stack(np.broadcast_arrays(x+sx*(a-radius)+r*np.cos(t),
                                         y+sy*(b-radius)+r*np.sin(t),
                                         z+zs[:, None]), axis=-1)
        colour = np.tile(paint(recipe), (*p.shape[:2], 1))
        colour[:, :, :3] *= np.array([.59, .66, .84, 1., 1.12, 1.])[:, None, None]
        uv = np.stack(np.meshgrid(np.linspace(0., .39, len(t)+1), zs*.015), axis=-1)
        k.loft(p, colour, uv)

    pad((64., 0., 17.64), (25., 15.4, 5.2), 4.3, GUN)
    pad((64., 0., 20.19), (23.7, 12.94, 1.36), 3.2, SEAL)
    for side in (-1., 1.):
        pad((64., 6.61*side, 20.29), (18.9, 2.15, 2.94), 1., LAGOON)
    pad((65.71, 0., 21.66), (15.83, 10.43, 3.1), 2.71, ('af501a', .48, .04, .18))
    pad((65.71, 0., 23.29), (15.71, 10.23, 1.62), 2.66, AMBER)
    for i in range(5):
        pad((60.52+2.53*i, 0., 24.19), (1.22, 7.72-.33*abs(i-2), .93),
            .57, ('dd731d', .51, .025, .24))
    pad((55.42, 0., 20.94), (.93, 5.26, .48), .44, EDGE)


def eye(k):
    # Integral lashing eye, oval aperture clear of the battery door.
    a, b = 36, 16
    u, t = np.meshgrid(np.arange(a)*2.*np.pi/a, np.arange(b)*2.*np.pi/b, indexing='ij')
    r = 6.46+1.46*np.cos(t)
    p = np.stack((-70.4+r*np.cos(u), 1.81*np.sin(t), -3.4+1.22*r*np.sin(u)), axis=-1)
    p = np.concatenate((p, p[:1]))
    uv = np.stack(np.meshgrid(np.linspace(0., .13, b+1), np.linspace(0., .58, a+1)), axis=-1)
    colour = np.tile(paint(GUN), (a+1, b, 1))
    colour[:, :, :3] *= (1.+.28*np.maximum(0., np.cos(t[0])))[None, :, None]
    k.loft(p, colour, uv, capped=False)


def build(lib):
    k = Case()
    shell(k)
    key(k)
    eye(k)
    k.write(lib)
    coxswain.grip(lib, 'SM_TorchHand', CURL, bore)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: lampglass.py OUTPUT')
    path = Path(sys.argv[1])
    path.mkdir(parents=True)
    library = Assets(path)
    build(library)
    library.commit()
