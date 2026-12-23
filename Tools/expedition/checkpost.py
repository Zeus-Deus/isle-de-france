"""Listening rail and fixed witness line. Usage: checkpost.py OUTPUT.

Work in Oren's bind frame (+Y his right). Only the finished post goes into
survey space; no actor translation is applied to that asset at runtime.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, mesh
from hardware import Kit, srgb
from sling import BRASS, COPPER, INK, LINE, PATINA, UP, WAX, WOOD


ORIGIN = (106.69, 2.36, -3.52150)
ASH = ('925634', .64, .0, .52)
STONE = ('55564d', .84, .0, .67)
TAR = ('2c211d', .53, .0, .37)
ROSE = ('ad6453', .73, .0, .56)
FRONT = (1, 0, 0)
ALONG = (0, 1, 0)
X = .5735
LINE_X, LINE_Z = .227, 1.024585618


def patinate(g):
    # Water finds the lower lip, but leaves a bright rub across the high spots.
    p, _, _, aux, c = g.parts[-1]
    x, y, z = p.T
    tide = np.cos(29*x-55*y+31*z)+.61*np.sin(107*x+167*y-101*z)
    green = np.clip(.46*tide+.28, 0., .95)[:, None]
    c[:, :3] += green*(srgb(PATINA[0])-c[:, :3])
    aux[:, 0] *= 1.-.56*green[:, 0]
    c[:, 3] += .2*green[:, 0]


def rail(g):
    # The unbroken flat between the rolled arrises is the sounding surface.
    # Grind it just shy of the fitted knuckle to allow for survey float32.
    top = 1.07497
    section = np.array([
        (.607, top), (.599, top), (.589, top), (.580, top), (.573, top),
        (.564, top), (.556, top), (.545, top), (.540, top), (.535, 1.072),
        (.532, 1.067), (.532, 1.051), (.532, 1.023), (.532, .986),
        (.541, .975), (.606, .975), (.615, .986), (.615, 1.002),
        (.615, 1.013), (.615, 1.021), (.615, 1.038), (.615, 1.049),
        (.615, 1.056), (.615, 1.067), (.612, 1.072), (.607, top)])
    # Split the flat cuts for narrow veins of latewood in the vertex dye.
    sections = []
    for a, b in zip(section[:-1], section[1:]):
        n = 1
        if a[0] == b[0] == .615 or a[1] == b[1] == top:
            n = int(np.ceil(np.linalg.norm(b-a)/.004))
        sections.extend(np.linspace(a, b, n, endpoint=False))
    section = np.array([*sections, section[-1]])
    length = np.r_[-.585, -.582, np.linspace(-.575, .512, 55), .519, .522]
    x, y = np.meshgrid(section[:, 0], length)
    z = np.broadcast_to(section[:, 1], x.shape).copy()
    bevel = np.clip(np.maximum(-y-.575, y-.512)*100., 0., 1.)**2
    x += .12*bevel*(X-x)
    z += .12*bevel*(1.025-z)
    # Localised paired nicks follow the public lip; leave the reading bed
    # alone. The shallowest loss is old enough for the edges to have eased.
    nick = (np.exp(-((y+.315)/.022)**2)+.47*np.exp(-((y+.259)/.018)**2)
            +.6*np.exp(-((y-.338)/.025)**2))*np.exp(-((x-.615)/.009)**2-((z-1.068)/.01)**2)
    x -= .003*nick
    z -= .004*nick
    p = np.stack((x, y, z), axis=2)
    arc = np.r_[0., np.linalg.norm(np.diff(section, axis=0), axis=1).cumsum()]
    u = np.broadcast_to(arc, x.shape)
    knot = np.exp(-((y+.19)/.103)**2-((z-1.016)/.014)**2)*np.clip((x-.588)/.018, 0., 1.)
    rings = 538*u+1.6*np.sin(7*y+u*20)+7*knot
    stain = np.exp(-((y+.45)/.055)**2)+np.exp(-((y-.425)/.045)**2)
    # Keep the ash quieter than the small checking line. The hardware
    # material adds its own fine breakup over the broad rift pattern.
    grain = (1.+.091*np.sin(rings)+.059*np.cos(811*u-5*y)+.027*np.cos(143*y+1600*u)
             -.31*stain-.26*knot-.19*nick)
    uv = np.stack((u*22., y*2.7), axis=2)
    g.add(p, mesh.grid(*x.shape), ASH, uv, grain)
    # Oil from years of tapping. A much shorter return over the front edge.
    v, _, _, aux, c = g.parts[-1]
    a, b, h = v.T
    rub = np.exp(-((b-.153+.16*(a-X))/.141)**2-((h-top)/.022)**2-((a-.569)/.055)**2)
    rub *= .87+.12*np.sin(322*a+4*b)
    c[:, :3] += rub[:, None]*(srgb('b88555')*grain.reshape(-1, 1)**.42-c[:, :3])
    c[:, 3] -= .17*rub
    aux[:, 1] -= .33*rub
    # End checks closed with dark splines. Their shoulders sit just proud
    # of the dark end grain under the copper straps.
    for end, order in [(0, [0, 1, 2]), (-1, [0, 2, 1])]:
        rim = p[end, :-1]
        j = np.arange(len(rim))
        faces = np.column_stack((np.full_like(j, len(rim)), j, np.roll(j, -1)))
        cap = np.vstack((rim, rim.mean(0)))
        g.add(cap, faces[:, order], WAX, cap[:, [0, 2]]*13)
        g.box((.57, length[end], 1.024), (.039, .003, .007), .001, TAR, (0, 9, 0), N=2)
        g.box((.57, length[end], 1.024), (.036, .004, .004), .001, ASH, (0, 9, 0), N=2)


def column(g, y, foot):
    # Hewn octagonal stiles swell into a tenon at the head and a long
    # replaceable wet shoe below. The bolts carry the load into the flag.
    steps = np.array([(foot-.016, .054), (foot+.035, .054), (foot+.084, .048),
                      (foot+.098, .044), (.325, .041), (.565, .038), (.788, .040),
                      (.905, .048), (.922, .055), (.970, .055), (.983, .034)])
    a = np.linspace(0, 2*np.pi, 17)+np.pi/8
    z, t = np.meshgrid(steps[:, 0], a, indexing='ij')
    radius = steps[:, 1, None]*(1.014-.062*np.cos(8*t))
    p = np.stack((X+radius*np.cos(t), y+radius*np.sin(t), z), axis=2)
    g.add(p, mesh.grid(*z.shape)[:, [0, 2, 1]], ASH, np.stack((t, z*3), axis=2),
          (.52+.27*z+.10*np.sin(17*t+6*z)+.12*np.cos(7*t-2*z)))
    for h, r, w, col in [(foot, .062, .046, PATINA), (foot+.066, .053, .012, COPPER),
                         (.920, .061, .041, COPPER)]:
        g.lathe((X, y, h), UP, [(0., r-.015), (0., r-.004), (.003, r),
                                (w-.003, r), (w, r-.004), (w, r-.015)], col, 16)
        patinate(g)
    # Straps over the rail are well outside either hand's arc.
    g.box((X, y, 1.025), (.092, .039, .107), .009, PATINA, N=3)
    for dy in (-.016, .016):
        g.box((X, y+dy, 1.026), (.093, .004, .108), .0015, COPPER, N=2)
    for h, reach in [(1.025, .049), (.939, .063), (foot+.022, .064)]:
        g.lathe((X, y, h), FRONT, [(reach-.011, .017), (reach, .017),
                                   (reach+.003, .014), (reach+.003, .007),
                                   (reach+.008, .006), (reach+.009, .0001)], BRASS, 12)
    for dx in (-.081, .081):
        g.shaft((X+dx, y, foot-.01), (X+dx, y, foot+.013), .012, INK, n=6)
        g.box((X+dx*.5, y, foot+.003), (.088, .038, .012), .003, PATINA, N=2)


def footing(g, y, inner, height):
    # Dressed shoulders on rescued stone; the longer one houses the fairlead.
    outer = .703
    cut = np.array([(outer-.032, -.117), (outer, -.082), (outer, .079),
                    (outer-.029, .116), (inner+.043, .116), (inner, .088),
                    (inner, -.095), (inner+.037, -.121), (outer-.032, -.117)])
    ring = cut-cut.mean(0)
    h = np.array([-.006, .014, height-.025, height-.007, height])
    p = np.empty((len(h), len(cut), 3))
    p[:, :, :2] = cut+[0., y]-ring*np.array([0., .006, .046, .080, .145])[:, None, None]
    p[:, :, 2] = h[:, None]
    level, step = np.meshgrid(h, np.arange(len(cut)), indexing='ij')
    g.add(p, mesh.grid(*level.shape)[:, [0, 2, 1]], STONE, np.stack((step, level*7), axis=2),
          .62+level*3.1+.19*np.sin(step*2.3+level*13))
    rim = p[-1, :-1]
    j = np.arange(len(rim))
    top = np.vstack((rim, rim.mean(0)))
    g.add(top, np.column_stack((np.full_like(j, len(rim)), j, np.roll(j, -1))),
          STONE, top[:, :2]*6, 1.16)


def line(g):
    # One sweep from the stone mouth, around the shoe and across to the
    # tuning pin. Keep the section circular under both finger pads; colour,
    # not displacement, describes the three waxed strands on this span.
    bend = .062
    z0 = LINE_Z-bend
    theta = np.linspace(0., np.pi/2, 25)
    y = np.r_[-.512, -.512, -.45-bend*np.cos(theta), np.linspace(-.437, -.025, 55)]
    z = np.r_[.134, .168, z0+bend*np.sin(theta), np.full(55, LINE_Z)]
    tilt = np.r_[0., 0., theta, np.full(55, np.pi/2)]
    arc = np.r_[0., np.hypot(np.diff(y), np.diff(z)).cumsum()]
    u, a = np.meshgrid(arc, np.linspace(0., 2*np.pi, 65), indexing='ij')
    radius = .009800
    v = radius*np.sin(a)
    p = np.stack((LINE_X+radius*np.cos(a), y[:, None]+v*np.cos(tilt[:, None]),
                  z[:, None]-v*np.sin(tilt[:, None])), axis=2)
    twist = .97-.64*(.5+.5*np.cos(3*a+u*183))**3+.08*np.sin(8*a+u*33)
    twist *= .84+.23*np.exp(-((y[:, None]+.16)/.079)**2)
    g.add(p, mesh.grid(*u.shape)[:, [0, 2, 1]], LINE, np.stack((u*15, a*.61), axis=2), twist)
    # Flax tracers spiralling down to the intake. Sink the inner edges into
    # the core so that no thread floats where it meets the guide.
    h = np.linspace(.155, z0-.017, 116)
    for start in range(3):
        a = 48*h+start*2*np.pi/3
        path = np.stack((LINE_X+.0094*np.cos(a), -.512+.0094*np.sin(a), h), axis=1)
        g.cord(path, .00115, WAX, n=5, s=1)
    for y0, n, col in [(-.385, 5, WAX), (-.362, 2, ROSE), (-.080, 4, WAX)]:
        for i in range(n):
            g.lathe((LINE_X, y0+.004*i, LINE_Z), ALONG,
                    [(0., .0094), (.001, .011), (.003, .011), (.004, .0094)], col, 14)


def fittings(g):
    # A cantilever on each side of the check. The far one carries the
    # grooved return wheel; the short tenon at the other end takes tension.
    z0 = LINE_Z-.062
    g.box((.413, -.45, z0), (.303, .064, .059), .008, WOOD, N=3)
    g.box((.393, -.021, LINE_Z), (.389, .045, .045), .007, WOOD, N=3)
    for h, y, x in [(z0, -.45, .289), (LINE_Z, -.021, .251)]:
        g.box((x, y, h), (.021, .058 if y > -.1 else .072, .068), .006, PATINA, N=2)
    g.lathe((X, -.021, LINE_Z), FRONT, [(.036, .015), (.044, .017),
            (.048, .014), (.05, .006), (.05, .0001)], COPPER, 14)
    g.lathe((LINE_X, -.021, LINE_Z), ALONG, [(-.034, .009), (-.032, .016),
            (-.025, .019), (.022, .019), (.030, .023), (.034, .022),
            (.034, .010), (.048, .009), (.049, .0001)], BRASS, 16)
    g.box((LINE_X, .021, LINE_Z), (.015, .012, .064), .004, COPPER, N=2)
    g.lathe((LINE_X, -.45, z0), FRONT, [(-.021, .007), (-.021, .058),
            (-.019, .064), (-.013, .065), (-.009, .060), (-.006, .054),
            (0., .052), (.006, .054), (.009, .060), (.013, .065),
            (.019, .064), (.021, .058), (.021, .007)], COPPER, 64)
    patinate(g)
    g.shaft((.198, -.45, z0), (.28, -.45, z0), .012, BRASS, n=12)
    g.lathe((LINE_X, -.512, .126), UP, [(-.01, .048), (.004, .047),
            (.009, .038), (.012, .028), (.030, .025), (.036, .029),
            (.041, .028), (.042, .014), (.028, .012), (.001, .012)], COPPER, 24)
    patinate(g)
    g.shaft((LINE_X, -.512, .124), (LINE_X, -.512, .136), .019, TAR, n=14)


def build(lib):
    g = Kit()
    for y, inner, h in [(-.45, .137, .126), (.425, .443, .107)]:
        footing(g, y, inner, h)
        column(g, y, h)
    rail(g)
    fittings(g)
    line(g)
    for p, *_ in g.parts:
        p[:] = ORIGIN+p*(-1., -1., 1.)
    g.write(lib, 'SM_FreightPost')


if __name__ == '__main__':
    assets = Assets(Path(sys.argv[1]))
    build(assets)
    assets.commit()
