"""Glass Row's market, open for the morning. Hall metres throughout.

Each counter keeps one trade. Nothing stands in a walking strip, on the proof
bench or in either crossing; goods for the back of the hall sit on the wall side.
The six pendants hang on the lights that FRowLight already places here.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, block, mesh
from hardware import Kit, srgb
from hearth_stock import (X, Y, Z, OAK, DARK, HONEY, IRON, COPPER, SOLDER, CLAY, SLIP,
                          plank, turned, rod, band, bend, stain)
from hearth_food import RIND, roll, spiral, steamer

LAMPS = ((54.38, -13.65, 2.56), (50.40, -13.00, 2.55), (48.57, -10.65, 2.57), (43.67, -13.28, 2.54),
         (38.56, -10.16, 2.54), (33.20, -13.38, 2.58), (28.52, -10.91, 2.58))
# Which of them burn oil. The others burn gas, whiter, as their light does.
OIL = (True, True, False, False, True, False, True)
CEILING = 2.965
# Flame, then the counter it stands on. Below every eye (1.80 and up), so a
# lamp lights a face bent over the work and never stands in front of one.
# Each stands in the notch between two baskets, or by the paper, clear of the scales.
LANTERNS = ((41.54, -11.17, 1.50, 1.177), (42.58, -11.17, 1.48, 1.177), (49.56, -11.13, 1.47, 1.14), (52.295, -11.17, 1.57, 1.254))
CRUST = ('a8662f', .74, .0, .46)
DARKCRUST = ('74401f', .78, .0, .5)
WICKER = ('8f6a3c', .82, .0, .72)
SACK = ('a08a64', .92, .0, .97)
INDIGO = ('27405c', .9, .0, .97)
RUST = ('8c4227', .9, .0, .97)
OCHRE = ('b98a3a', .9, .0, .97)
CREAM = ('cdbf9f', .9, .0, .97)
SEA = ('4d7a74', .9, .0, .97)
GLAZE = ('3f6f69', .3, .0, .24)
LEAF = ('56642f', .66, .0, .42)
GRAIN = ('c79a52', .86, .0, .6)
SALT = ('d8d5c8', .7, .0, .5)
PAPER = ('d5c9a8', .88, .0, .3)


def moved(k, start, shift, yaw=0., about=(0., 0., 0.)):
    if yaw:
        k.turn(np.array(about, float), (0, 0, yaw), start)
    for p, *_ in k.parts[start:]:
        p += shift


def basket(k, at, r, h, rng, color=WICKER):
    at = np.asarray(at, float)
    start = len(k.parts)
    rows = np.linspace(0, 1, 10)
    wall = [(h*t, r*(.78+.22*t**.7)+.0035*(-1)**i) for i, t in enumerate(rows)]
    turned(k, at, Z, wall+[(h+.012, r+.002), (h+.008, r-.014), (.018, r*.74)], color, 30, True)
    rod(k, at+.004*Z, at+.02*Z, r*.76, color, 24)
    band(k, at+h*Z, Z, r+.008, .02, .022, DARK if rng.random() < .4 else color, 30)
    for p, _, _, _, c in k.parts[start:]:
        a = np.arctan2(p[:, 1]-at[1], p[:, 0]-at[0])
        c[:, :3] *= (.9+.16*np.sin(15*a+140*(p[:, 2]-at[2])))[:, None]


def loaf(k, at, length, width, rng, color=CRUST, yaw=0.):
    at = np.asarray(at, float)
    start = len(k.parts)
    s = np.linspace(-1, 1, 19)
    turned(k, (0, 0, 0), X, [(.5*length*u, max(.002, .5*width*(1-abs(u)**2.7)**.55)) for u in s], color, 22)
    phase = rng.uniform(0, 6)
    for p, _, _, _, c in k.parts[start:]:
        x, y, z = p.T.copy()
        p[:, 2] = np.where(z < 0, z*.62, z*.86)+.31*width
        cutline = np.exp(-(((x/length*4+.8*y/width+phase) % 1-.5)/.13)**2)*np.clip(z/width*3, 0, 1)
        p[:, 2] -= .05*width*cutline
        c[:, :3] *= (.86+.22*np.clip(-z/width, 0, 1)+.62*cutline+.08*np.sin(41*x+phase))[:, None]
    moved(k, start, at, yaw)


def heap(k, at, r, make, count, rng, rise=.05):
    # Bottom ring first, then the ones that found a hollow.
    for i in range(count):
        t = (i+.5)/count
        a = i*2.39996+rng.uniform(-.2, .2)
        d = r*np.sqrt(1-t)*.86
        make(np.asarray(at)+[d*np.cos(a), d*np.sin(a), rise*t*2.1+rng.uniform(0, .006)])


def settle(count, r, R, h, rng):
    """Drop spheres into a basket one at a time; each rolls to the lowest gap."""
    placed = []

    def rest(q):
        z = np.full(len(q), .0215+r)
        # The wall leans out. A piece beside it sits as high as it must.
        reach = np.hypot(*q.T)+r+.012
        z = np.maximum(z, h*(reach/R-.76)/.2)
        for c in placed:
            d = 4*r*r-((q-c[:2])**2).sum(1)
            z = np.maximum(z, np.where(d > 0, c[2]+np.sqrt(np.maximum(d, 0)), 0))
        return z
    for _ in range(count):
        a, d = rng.uniform(0, 2*np.pi, 900), (R-r-.012)*np.sqrt(rng.uniform(0, 1, 900))
        q = np.stack((d*np.cos(a), d*np.sin(a)), -1)
        z = rest(q)
        best, step = q[z.argmin()], .02
        while step > 2e-5:
            near = best+rng.normal(size=(160, 2))*step
            near = np.vstack((best, near[np.hypot(*near.T) < R-r-.012]))
            best = near[rest(near).argmin()]
            step *= .72
        placed.append(np.r_[best, rest(best[None])])
    return np.array(placed)


def guava(k, at, scale, rng):
    """One whole fruit about its own centre: green shoulder, warm cheek, dry calyx."""
    at = np.asarray(at, float)
    start = len(k.parts)
    t = np.linspace(-1, 1, 33)*np.pi/2
    long, wide = rng.uniform(.95, 1.03), rng.uniform(.95, 1.0)
    turned(k, (0, 0, 0), Z, [(.0585*long*np.sin(a)-.0028*np.exp(-((a-1.57)/.22)**2), max(.0006, .0590*wide*np.cos(a))) for a in t], RIND, 44)
    phase, cheek, ripe = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(.0, 1.)
    p, _, _, _, c = k.parts[start]
    a = np.arctan2(p[:, 1], p[:, 0])
    p[:, :2] *= (1+.018*np.sin(3*a+phase)+.008*np.sin(5*a-phase))[:, None]
    warm = np.clip(.5+.42*np.cos(a-cheek)-6.*p[:, 2], 0, 1)*(.35+.65*ripe)
    green, blush = np.array([.29, .34, .085]), np.array([.56, .27, .075])
    c[:, :3] = green+(blush-green)*warm[:, None]
    c[:, :3] *= (1+.05*np.sin(17*a+90*p[:, 2]+phase)+.04*np.sin(31*a-140*p[:, 2]))[:, None]
    turned(k, (0, 0, .0535*long), Z, [(0, .0085), (.0025, .0075), (.0035, .004), (.0045, .001)], ('5b4a28', .85, .0, .5), 10)
    rod(k, (0, 0, .056*long), (.003, .002, .056*long+rng.uniform(.004, .013)), .0018, DARK, 7)
    for p, *_ in k.parts[start:]:
        p *= scale
        p += at


PILES = ((41.28, 5101, 19), (41.80, 5102, 20))
GUAVA = .0465


def piles():
    """Both fruit baskets, hall metres. The last piece in each is Suri's: she
    carries one fruit between those two seats, so neither is baked in."""
    return [settle(n+1, GUAVA, .225, .115, np.random.default_rng(seed))+[x, -10.98, 1.177] for x, seed, n in PILES]


def filled(k, places, rng):
    for c in places:
        start = len(k.parts)
        guava(k, np.zeros(3), rng.uniform(.95, 1.0)*GUAVA/.060, rng)
        k.turn(np.zeros(3), (rng.uniform(-150, 150), rng.uniform(-70, 70), rng.uniform(0, 360)), start)
        for p, *_ in k.parts[start:]:
            p += c


def vessel(k, at, r, h, color, shape, rng):
    at = np.asarray(at, float)
    if shape == 'bowl':
        out = [(0, .42), (.05, .45), (.09, .43), (.3, .7), (.62, .91), (.94, 1.), (1., .99)]
        inside = [(.97, .945), (.6, .84), (.3, .6), (.16, .3)]
    elif shape == 'jar':
        out = [(0, .55), (.05, .6), (.3, .92), (.52, 1.), (.72, .9), (.86, .62), (.91, .56), (.97, .62), (1., .61)]
        inside = [(.97, .53), (.87, .5), (.7, .8), (.3, .8)]
    else:
        out = [(0, .72), (.04, .76), (.5, .83), (.93, .95), (1., .98)]
        inside = [(.98, .88), (.5, .74), (.1, .64)]
    start = len(k.parts)
    turned(k, at, Z, [(a*h, b*r) for a, b in out+inside], color, 28, True)
    rod(k, at+.02*h*Z, at+.14*h*Z, .5*r, color, 20)
    a0 = rng.uniform(0, 6)
    for p, _, _, _, c in k.parts[start:]:
        a = np.arctan2(p[:, 1]-at[1], p[:, 0]-at[0])
        c[:, :3] *= (.95+.08*np.sin(3*a+a0)+.05*np.sin(260*(p[:, 2]-at[2])))[:, None]


def sack(k, at, r, h, rng, color=SACK, fill=None):
    at = np.asarray(at, float)
    start = len(k.parts)
    side = [(0, .7), (.03, .86), (.18, 1.), (.45, .99), (.7, .9), (.86, .8)]
    side += [(.95, .83), (1., .9), (.97, .93), (.93, .86), (.88, .7)] if fill else [(.92, .42), (.95, .2), (1., .3), (1.05, .36), (1.06, .05)]
    turned(k, at, Z, [(a*h, b*r) for a, b in side], color, 30, bool(fill))
    a0, b0 = rng.uniform(0, 6, 2)
    for p, _, _, _, c in k.parts[start:]:
        d = p-at
        a = np.arctan2(d[:, 1], d[:, 0])
        q = np.clip(d[:, 2]/h, 0, 1.1)
        crease = np.sin(7*a+a0+5*q)*.5+np.sin(4*a+b0-3*q)
        p[:, :2] += d[:, :2]*(.035*crease*(.3+q))[:, None]
        p[:, 0] += .05*r*np.sin(b0)*q*q
        c[:, :3] *= (.92+.09*crease)[:, None]
    if fill:
        start = len(k.parts)
        turned(k, at+.8*h*Z, Z, [(0, .8*r), (.05*h, .62*r), (.1*h, .3*r), (.115*h, .02*r)], fill, 26)
        for p, _, _, _, c in k.parts[start:]:
            c[:, :3] *= (.86+.24*rng.random(len(p)))[:, None]


def grains(k, at, r, h, color, rng):
    """A poured heap: slumped to one side, rough at the scale of a handful."""
    n, m = 44, 96
    a = np.linspace(0, 2*np.pi, m)
    d = np.linspace(0, 1, n)
    phase = rng.uniform(0, 6, 4)
    coarse = rng.normal(size=(n, m))
    coarse[:, -1] = coarse[:, 0]
    dd, aa = np.meshgrid(d, a, indexing='ij')
    z = h*np.maximum(0, 1-dd**1.25)*(1+.16*np.cos(aa+phase[0]))
    scoop = np.exp(-((dd*np.cos(aa-phase[1])-.42)/.24)**2-((dd*np.sin(aa-phase[1]))/.3)**2)
    z += -.42*h*scoop+.0021*coarse*np.minimum(1, dd*6)+.002*np.sin(9*aa+phase[2]+14*dd)
    p = np.stack((at[0]+r*dd*np.cos(aa), at[1]+r*dd*np.sin(aa), at[2]+z), -1)
    uv = np.stack((dd*np.cos(aa), dd*np.sin(aa)), -1)*r*11
    k.add(p, mesh.grid(n, m), color, uv, (.84+.13*coarse.clip(-1.6, 1.6)).clip(.5, 1.12))


def folded(k, at, size, layers, colors, rng):
    x, y, z = at
    w, d, t = size
    for i in range(layers):
        dx, dy = rng.uniform(-.008, .008, 2)
        color = colors[i % len(colors)]
        s = rng.uniform(.93, 1.02)
        k.box((x+dx, y+dy, z+t*(i+.5)), (w*s, d*s, t*.97), t*.46, color, N=4)
        # The turned edge of the cloth, a darker line between two leaves.
        plank(k, (x+dx, y+dy-.5*d*s+.004, z+t*(i+.5)), (w*s*.96, .006, t*.13), DARK, .001)


def bolt(k, at, length, r, color, rng, yaw=0.):
    start = len(k.parts)
    turned(k, (0, 0, 0), X, [(-length/2, r*.96), (-length/2+.006, r), (length/2-.006, r), (length/2, r*.96)], color, 26)
    for s in (-1, 1):
        for q in (.76, .5, .27):
            band(k, (s*(length/2+.0006), 0, 0), X, r*q, .004, .003, DARK, 22)
    rod(k, (-length/2-.03, 0, 0), (length/2+.03, 0, 0), .011, OAK, 10)
    for p, _, _, _, c in k.parts[start:start+1]:
        a = np.arctan2(p[:, 2], p[:, 1])
        c[:, :3] *= (.95+.1*np.sin(3*a+17*p[:, 0]))[:, None]
    moved(k, start, np.asarray(at)+r*Z, yaw)


def crate(k, at, size, rng, yaw=0.):
    start = len(k.parts)
    w, d, h = size
    rows = max(2, round(h/.105))
    for i in range(rows):
        z = h*(i+.5)/rows
        color = (OAK, HONEY, OAK, DARK)[rng.integers(4)]
        for s in (-1, 1):
            plank(k, (0, s*(d/2-.009), z), (w, .017, h/rows-.012), color, .003)
            plank(k, (s*(w/2-.009), 0, z), (.017, d-.036, h/rows-.012), color, .003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            plank(k, (sx*(w/2-.034), sy*(d/2-.034), h/2), (.034, .034, h), DARK, .003)
    plank(k, (0, 0, .016), (w-.03, d-.03, .02), OAK, .002)
    moved(k, start, np.asarray(at, float), yaw)


def leaf(k, at, yaw, length, rng):
    """A soft blade: cupped along its rib, drooping from the stalk, ruffled edge."""
    at = np.asarray(at, float)
    ph, droop, rise = rng.uniform(0, 6), rng.uniform(.7, 1.5), rng.uniform(.25, .8)
    wide = length*rng.uniform(.24, .33)
    c, s = np.cos(yaw), np.sin(yaw)
    tone = np.array([.075, .125, .028])*rng.uniform(.7, 1.45)
    for side in (1, -1):
        def f(u, v):
            t = 2*v-1
            w = wide*np.sin(np.pi*np.clip(u, .02, 1)**.72)*(1+.07*np.sin(19*u+ph))
            x = length*u
            y = w*t
            z = length*(rise*u-.5*droop*u*u)+.45*wide*t*t*np.sin(np.pi*u)+.05*wide*np.sin(23*u+ph)*abs(t)+side*.0004
            return at[0]+c*x-s*y, at[1]+s*x+c*y, at[2]+z
        k.sheet(f, (17, 9), LEAF, (0, 0, .6, .3), side)
        p, _, _, _, col = k.parts[-1]
        d = (p-at)@np.array([-s, c, 0])
        rib = np.exp(-(d/(.06*wide))**2)
        col[:, :3] = tone*(1+.9*rib)[:, None]


def balance(k, at):
    at = np.asarray(at, float)
    turned(k, at, Z, [(0, .085), (.012, .085), (.02, .03), (.03, .014), (.34, .011), (.35, .02), (.37, .012), (.385, .002)], COPPER, 24)
    rod(k, at+[-.21, 0, .362], at+[.21, 0, .338], .007, SOLDER, 10)
    for x, z in ((-.21, .362), (.21, .338)):
        for a in (0, 2.09, 4.19):
            rod(k, at+[x, 0, z], at+[x+.08*np.cos(a), .08*np.sin(a), z-.215], .0017, IRON, 6)
        turned(k, at+[x, 0, z-.232], Z, [(0, .03), (.004, .055), (.016, .083), (.019, .083), (.007, .052), (.004, .02)], COPPER, 26, True)
        rod(k, at+[x, 0, z-.231], at+[x, 0, z-.227], .04, COPPER, 20)
    for i, r in enumerate((.021, .017, .013)):
        turned(k, at+[.12+.05*i, -.1, 0], Z, [(0, r*.94), (.002, r), (.022-.003*i, r), (.025-.003*i, r*.8), (.027-.003*i, r*.3), (.036-.003*i, r*.36), (.039-.003*i, r*.1)], IRON, 18)


class Smooth(Kit):
    """A kit whose rounded parts are shaded round: no line where a lathe pass closes."""

    def write(self, assets, name, mat='M_SurveyMetal', nanite=False, collision=False):
        p, t, uv, aux, c = [np.vstack(x) for x in zip(*self.parts)]
        assets.add(name, mat, p, t, uv, aux, c, n=soften(p, t), nanite=nanite, collision=collision)


def soften(p, t, angle=40.):
    """Share normals between vertices at one place when their faces nearly agree."""
    face_n = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])
    raw = np.zeros_like(p)
    for i in range(3):
        np.add.at(raw, t[:, i], face_n)
    size = np.linalg.norm(raw, axis=1)
    own = raw/np.maximum(size, 1e-20)[:, None]
    _, place = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    place = place.ravel()
    order = np.argsort(place, kind='stable')
    cuts = np.flatnonzero(np.diff(place[order]))+1
    out = own.copy()
    limit = np.cos(np.radians(angle))
    for g in np.split(order, cuts):
        if len(g) > 1:
            near = own[g]@own[g].T > limit
            out[g] = near@raw[g]
    size = np.linalg.norm(out, axis=1)
    out = np.where(size[:, None] > 1e-20, out/np.maximum(size, 1e-20)[:, None], own)
    # A sliver's own direction is noise; the encoder replaces a null normal.
    return out


def valance(k, canvas, a, b, color, stripe, seed):
    """Heavy cloth nailed along the public face, sagging between its ties.

    The stripes are separate widths sewn edge to edge, so their edges are as
    sharp as the seam and not as coarse as the mesh."""
    n = max(3, round((b-a)/.62))
    y = -11.262

    def cloth(x, v, back):
        u = (x-a)/(b-a)
        sag = abs(np.sin(np.pi*n*u))
        # Loose folds deepen towards the hem; no two bays hang alike.
        fold = np.sin(np.pi*n*u*5+seed)*.42+.34*np.sin(np.pi*n*u*9.3+2*seed)+.24*np.sin(np.pi*n*u*3.1-seed)
        drop = .20+.052*sag+.010*np.sin(23*u+seed)
        out = .020*fold*v**1.2+.012*sag*v+.004*np.sin(61*u+3*seed)*v**3
        # Turned up twice at the foot: three thicknesses, drawn in at each stitch.
        turn = np.clip((v-.858)/.016, 0, 1)
        puff = .0030*turn*turn*(3-2*turn)*(1+.16*np.sin(x*598+seed))
        return np.stack(np.broadcast_arrays(x, y-back-out-(puff if back else -puff), 2.418-.022*sag-drop*v), -1), out

    edges = [a]
    while edges[-1] < b-1e-9:
        i = len(edges)-1
        edges.append(min(b, a+.31*((i+1)//2)+(.1054 if i % 2 == 0 else 0.)))
    v = np.r_[np.linspace(0, .84, 11), .858, .863, .868, .874, .90, .95, 1.][None, :]
    for back, side in ((.0045, -1), (0., 1)):
        for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
            if x1-x0 < 1e-4:
                continue
            x = np.linspace(x0, x1, max(4, round((x1-x0)/.012)))[:, None]
            p, out = cloth(x, v, back)
            h = 1e-4
            du = cloth(x+h, v, back)[0]-cloth(x-h, v, back)[0]
            dv = cloth(x, v+h, back)[0]-cloth(x, v, back)[0]
            normal = np.cross(du, dv)
            # The outer face looks at the paving (-Y), the lining at the stall.
            normal *= np.sign(normal[..., 1:2])*(1 if back == 0. else -1)
            normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
            t = mesh.grid(*p.shape[:2])
            q = p.reshape(-1, 3)
            facing = np.cross(q[t[:, 1]]-q[t[:, 0]], q[t[:, 2]]-q[t[:, 0]]).mean(0)
            if facing@normal.reshape(-1, 3).mean(0) < 0:
                t = t[:, [0, 2, 1]]
            shade = srgb((stripe if i % 2 == 0 else color)[0])
            seat = np.stack(np.broadcast_arrays(x-a, .26*v), -1)
            drop = np.stack(np.broadcast_arrays(v, np.full_like(x, float(i))), -1)
            c = np.r_[shade, 1.]*np.ones((*p.shape[:2], 4))
            c[..., :3] *= np.clip(.93+7*out, .74, 1.08)[..., None]
            canvas.append((q, t, normal.reshape(-1, 3), seat.reshape(-1, 2), drop.reshape(-1, 2), c.reshape(-1, 4)))
    # The foot itself is a fold, not a cut edge.
    for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
        if x1-x0 < 1e-4:
            continue
        x = np.linspace(x0, x1, max(4, round((x1-x0)/.006)))[:, None]
        front, out = cloth(x, np.ones((1, 1)), .0045)
        rear = cloth(x, np.ones((1, 1)), 0.)[0]
        w = np.linspace(0, np.pi, 7)[None, :, None]
        mid, half = .5*(front+rear), .5*(front-rear)
        r = np.linalg.norm(half, axis=-1, keepdims=True)
        p = mid+half*np.cos(w)-np.array([0, 0, 1.])*r*np.sin(w)
        normal = half/r*np.cos(w)-np.array([0, 0, 1.])*np.sin(w)
        t = mesh.grid(*p.shape[:2])
        q = p.reshape(-1, 3)
        facing = np.cross(q[t[:, 1]]-q[t[:, 0]], q[t[:, 2]]-q[t[:, 0]])
        if np.einsum("ij,ij->i", facing, normal.reshape(-1, 3)[t].mean(1)).sum() < 0:
            t = t[:, [0, 2, 1]]
        c = np.r_[srgb((stripe if i % 2 == 0 else color)[0]), 1.]*np.ones((*p.shape[:2], 4))
        c[..., :3] *= np.clip(.86+7*out, .68, 1.0)[..., None]
        seat = np.stack(np.broadcast_arrays(x-a, .26+.005*w[..., 0]), -1)
        drop = np.stack(np.broadcast_arrays(np.ones_like(x), np.full((1, 7), float(i))), -1)
        canvas.append((q, t, normal.reshape(-1, 3), seat.reshape(-1, 2), drop.reshape(-1, 2), c.reshape(-1, 4)))
    rod(k, (a, y+.004, 2.418), (b, y+.004, 2.418), .012, OAK, 12)
    # The pole hangs from the slabs on flat iron, with a cord at each tie.
    for x in np.linspace(a+.16, b-.16, 3):
        plank(k, (x, y+.004, .5*(2.418+CEILING)), (.022, .006, CEILING-2.40), IRON, .001)
        band(k, (x, y+.004, 2.418), X, .016, .005, .026, IRON, 16)
        turned(k, (x, y+.004, CEILING-.014), Z, [(0, .012), (.003, .036), (.03, .04)], IRON, 16)
    for i in range(n+1):
        band(k, (a+(b-a)*min(max(i/n, .004), .996), y+.002, 2.412), X, .0165, .004, .011, CREAM, 14)


def awnings(lib, canvas):
    start = np.cumsum([0]+[len(q[0]) for q in canvas])
    p, _, n, uv, uv1, c = [np.vstack([q[i] for q in canvas]) for i in range(6)]
    t = np.vstack([q[1]+s for q, s in zip(canvas, start)])
    shader = (Path(__file__).parent/'shaders'/'awning.hlsl').read_text(encoding='ascii')
    lib.material('M_MarketCanvas', block('Striped canvas / hem and lamp smoke', shader, 'Albedo Nrm Rough Spec',
                                         Seat='UV', Drop='UV1', Body='Vertex', Fleck='T_Patch'))
    lib.add('SM_MarketAwning', 'M_MarketCanvas', p, t, uv, uv1, c, n=n)


def shift(k, call, to, origin, yaw=0.):
    start = len(k.parts)
    call(k)
    moved(k, start, np.subtract(to, origin), yaw, origin)


def counters(k, canvas):
    rng = np.random.default_rng(4417)
    # Cloth and thread, by the west crossing.
    z = 1.194
    folded(k, (29.95, -10.98, z), (.40, .30, .034), 7, (INDIGO, SEA, INDIGO, CREAM), rng)
    folded(k, (30.46, -10.99, z), (.38, .31, .032), 5, (RUST, OCHRE, RUST), rng)
    folded(k, (30.93, -10.97, z), (.36, .29, .035), 8, (CREAM, CREAM, SEA), rng)
    for i, c in enumerate((OCHRE, RUST, INDIGO)):
        bolt(k, (31.62, -10.88-.13*i, z), .62, .058, c, rng, rng.uniform(-3, 3))
    bolt(k, (31.62, -10.945, z+.104), .58, .055, CREAM, rng, 2)
    for i in range(5):
        at = np.array([32.08+.05*(i % 3), -10.83-.075*i, z])
        turned(k, at, Z, [(0, .024), (.006, .024), (.008, .013), (.012, .02), (.052, .02), (.056, .013), (.058, .024), (.064, .024)],
               (INDIGO, RUST, OCHRE, SEA, CREAM)[i], 16)
    # Bread and small steamed things. The oven is up the street.
    z = 1.231
    for i, (x, r) in enumerate(((35.98, .21), (36.52, .19))):
        basket(k, (x, -10.985, z), r, .13, rng)
        heap(k, (x, -10.985, z+.024), r*.78, lambda p: loaf(k, p, rng.uniform(.15, .2), rng.uniform(.082, .1), rng,
             CRUST if rng.random() < .7 else DARKCRUST, rng.uniform(0, 180)), 13, rng, .072)
    shift(k, steamer, (37.05, -10.98, z), (.008, -1.058, -.141))
    plank(k, (37.62, -10.98, z+.012), (.52, .34, .024), HONEY, .006)
    for i in range(12):
        at = np.array([37.42+.13*(i % 4), -11.09+.105*(i//4), z+.024])
        (spiral if i % 3 else roll)(k, at, rng.uniform(.8, .95), rng.uniform(0, 6))
    for i in range(3):
        loaf(k, (38.2+.02*i, -11.1+.13*i, z), .34, .115, rng, (CRUST, DARKCRUST, CRUST)[i], 90+rng.uniform(-8, 8))
    # Thrown ware, nested the way it was carried here.
    z = 1.201
    for x, y, r, n, c in ((38.98, -10.98, .115, 5, CLAY), (39.28, -10.90, .092, 7, GLAZE), (39.50, -11.08, .1, 4, SLIP)):
        for i in range(n):
            vessel(k, (x+rng.uniform(-.003, .003), y+rng.uniform(-.003, .003), z+.031*i), r, .078, c, 'bowl', rng)
    for x, y, r, h, c in ((39.86, -10.92, .095, .23, CLAY), (40.10, -11.06, .075, .17, GLAZE), (40.32, -10.88, .1, .27, SLIP), (40.52, -11.07, .068, .15, CLAY)):
        vessel(k, (x, y, z), r, h, c, 'jar', rng)
    # Fruit, greens and a dish of salt. The scale is between the two of them.
    z = 1.177
    for i, (x, seats) in enumerate(zip((41.28, 41.80), piles())):
        basket(k, (x, -10.98, z), .225, .115, rng, WICKER if i else HONEY)
        filled(k, seats[:-1], rng)
    # A hand has to get round each pan.
    balance(k, (42.385, -10.95, z))
    basket(k, (43.00, -10.98, z), .21, .10, rng)
    for i in range(46):
        a, d = i*2.39996, .165*np.sqrt((i+.5)/46)
        base = np.array([43.00+d*np.cos(a), -10.98+d*np.sin(a), z+.07])
        lean = np.array([np.cos(a)*.10*(d/.165)+rng.uniform(-.03, .03), np.sin(a)*.10*(d/.165)+rng.uniform(-.03, .03), rng.uniform(.10, .15)])
        bend(k, [base, base+lean*[.4, .4, .7], base+lean*[1.25, 1.25, .92]], .006, LEAF, 6, 2)
        for b in range(2):
            leaf(k, base+lean*([1.05, 1.05, .9] if b else [.7, .7, .62]), a+rng.uniform(-.9, .9), rng.uniform(.075, .125), rng)
    vessel(k, (43.39, -10.96, z), .16, .10, CLAY, 'bowl', rng)
    grains(k, (43.39, -10.96, z+.062), .122, .05, SALT, rng)
    # Printed runs and stock, well clear of the visitors' copy bench.
    z = 1.14
    for i, (x, n) in enumerate(((49.86, 26), (50.22, 17), (50.60, 33))):
        for j in range(n//3):
            dx, dy = rng.uniform(-.005, .005, 2)
            plank(k, (x+dx, -10.99+dy, z+.006+.0115*j), (.27, .37, .0108), PAPER, .001, axis=2)
        plank(k, (x, -10.99, z+.0115*(n//3)+.004), (.03, .378, .003), (RUST, INDIGO, OCHRE)[i], .0005, axis=2)
    for i in range(4):
        vessel(k, (50.98+.075*(i % 2), -11.07+.12*(i//2), z), .034, .075, (GLAZE, CLAY)[i % 2], 'cup', rng)
    # Dry goods by weight, nearest the street.
    z = 1.254
    for x, c in ((51.80, GRAIN), (52.13, SALT), (52.46, RIND)):
        basket(k, (x, -10.98, z), .165, .12, rng)
        start = len(k.parts)
        grains(k, (x, -10.98, z+.085), .142, .058, c, rng)
    balance(k, (53.20, -10.93, z))
    for i, (x, r, h) in enumerate(((53.62, .085, .21), (53.84, .07, .17), (54.05, .09, .25), (54.28, .075, .19))):
        vessel(k, (x, -10.92-.11*(i % 2), z), r, h, (GLAZE, CLAY, SLIP, GLAZE)[i], 'jar', rng)
    for a, b, c, s, seed in ((29.64, 32.28, INDIGO, CREAM, .4), (35.68, 38.59, OCHRE, CREAM, 1.7), (40.94, 43.93, RUST, OCHRE, 2.9),
                             (51.66, 54.56, SEA, CREAM, 4.2)):
        valance(k, canvas, a, b, c, s, seed)


def rests(k):
    """Where the water jar is set down: two rails on a block at each counter."""
    for x, top in ((43.70, 1.177), (52.80, 1.254)):
        for s in (-1, 1):
            plank(k, (x+s*.071, -11.2125, 1.314), (.036, .325, .024), COPPER, .004)
            plank(k, (x+s*.071, -11.165, .5*(top+1.302)), (.05, .17, 1.302-top), OAK, .004)
        plank(k, (x, -11.075, .5*(top+1.302)), (.10, .03, 1.302-top-.004), DARK, .003)


def jar(k):
    """Stoppered water jar, on the same foot as the works' own clay."""
    line = np.array([(0, .078), (.004, .086), (.030, .101), (.085, .115), (.150, .117), (.205, .104), (.245, .078),
                     (.268, .058), (.286, .053), (.298, .058), (.305, .061), (.311, .057)])
    walk = np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()]
    s = np.unique(np.r_[np.linspace(0, walk[-1], 84), walk])
    z, r = PchipInterpolator(walk, line)(s).T
    turned(k, (0, 0, 0), Z, [(0, .00001), (0, .078)], CLAY, 96)
    turned(k, (0, 0, 0), Z, [(.311, .057), (.311, .00001)], CLAY, 96)
    # Two halves that mirror one another's grain, joined under the hands: the
    # clay runs across both joins without a step in colour or in relief.
    for side in (1, -1):
        a = np.linspace(-np.pi/2, np.pi/2, 49)*side
        p = np.stack(np.broadcast_arrays(r[:, None]*side*np.cos(a), r[:, None]*np.sin(a), z[:, None]), -1)
        f = mesh.grid(*p.shape[:2])
        q = p.reshape(-1, 3)
        way = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])
        if (way[:, :2]*q[f[:, 0], :2]).sum() < 0:
            f = f[:, [0, 2, 1]]
        uv = np.stack(np.broadcast_arrays(np.arcsin(np.sin(a))/(2*np.pi)+.25, 5*s[:, None]), -1)
        k.add(p, f, CLAY, uv)
        q, _, _, _, c = k.parts[-1]
        turn = np.arctan2(q[:, 1], q[:, 0])
        edge = .168+.012*np.sin(3*turn+.6)+.008*np.sin(7*turn+2)
        # Thrown rings, a slow drift in the firing, then the glaze run over both.
        c[:, :3] *= (1+.04*np.cos(q[:, 2]*620)+.07*np.sin(2*turn+11*q[:, 2]+.4)+.045*np.sin(5*turn-23*q[:, 2]))[:, None]
        glazed = np.clip((q[:, 2]-edge)/.006, 0, 1)[:, None]
        c[:, :3] = c[:, :3]*(1-glazed)+np.array([.060, .150, .135])*glazed*(1+.10*np.sin(4*turn+31*q[:, 2]))[:, None]
    turned(k, (0, 0, .305), Z, [(0, .046), (.012, .049), (.026, .047), (.030, .040), (.031, .00001)], OAK, 40)
    for r, z in ((.0655, .272), (.0625, .279)):
        t = np.linspace(0, 2*np.pi, 25)
        bend(k, [(r*np.cos(u), r*np.sin(u), z) for u in t[:-1]]+[(r, 0, z)], .0042, CREAM, 48, 7)


def racks(k):
    # The two framed bays between counters: skeins to the west, pans east.
    rng = np.random.default_rng(77)
    for i, (x, color) in enumerate(zip(np.linspace(32.66, 33.36, 6), (INDIGO, CREAM, RUST, OCHRE, SEA, INDIGO))):
        for s in (-1, 1):
            bend(k, [(x, -10.955+.026*s, 1.93), (x+.008*s, -10.955+.034*s, 1.72), (x, -10.955+.03*s, 1.50+.02*(i % 3)), (x, -10.955, 1.46+.02*(i % 3))],
                 .021, color, 10, 4)
        band(k, (x, -10.955, 1.80), Z, .054, .006, .02, DARK, 18)
    for i, x in enumerate((32.72, 33.02, 33.32)):
        folded(k, (x, -10.96, 1.10), (.26, .30, .03), 3+i, ((RUST, CREAM), (SEA, INDIGO), (OCHRE, CREAM))[i], rng)
    for i, (x, r) in enumerate(((44.27, .10), (44.52, .125), (44.79, .09), (45.0, .075))):
        rod(k, (x, -10.955, 1.90), (x, -10.955, 1.80-.02*i), .005, IRON, 8)
        turned(k, (x, -10.955, 1.80-.02*i-r), Y, [(-.014, r*.2), (-.012, r*.72), (.018, r), (.022, r), (-.004, r*.7), (-.007, r*.2)], COPPER, 30)
    for x, r, h, c in ((44.32, .12, .16, COPPER), (44.66, .10, .2, IRON), (44.98, .085, .13, COPPER)):
        vessel(k, (x, -10.97, .987), r, h, c, 'cup', rng)


def storage(k):
    """Along the closed wall: what came up on the freight and hasn't been sold."""
    rng = np.random.default_rng(902)
    f = .322
    for x, y, w, d, h, yaw in ((29.95, -15.02, .62, .46, .40, 4), (29.98, -15.04, .56, .42, .34, -7), (30.72, -15.0, .58, .48, .44, -3),
                               (43.05, -15.05, .64, .46, .42, 2), (43.78, -14.99, .56, .46, .36, -8), (43.10, -15.06, .56, .42, .33, 9),
                               (55.05, -15.0, .6, .48, .42, -5)):
        z = f
        if (x, w) == (29.98, .56):
            z = f+.402
        if (x, yaw) == (43.10, 9):
            z = f+.422
        crate(k, (x, y, z), (w, d, h), rng, yaw)
    for x, y, r, h, fill in ((31.62, -15.02, .215, .52, None), (32.08, -15.08, .2, .5, GRAIN), (32.02, -14.66, .2, .47, None),
                             (36.62, -15.06, .22, .54, GRAIN), (37.10, -15.02, .21, .5, SALT), (52.35, -15.04, .22, .55, None),
                             (52.84, -15.08, .2, .5, None), (53.32, -15.02, .21, .52, GRAIN)):
        sack(k, (x, y, f), r, h, rng, SACK if rng.random() < .7 else CREAM, fill)
    for x, y, r, h, c in ((38.72, -15.04, .2, .62, CLAY), (39.18, -15.10, .17, .52, GLAZE), (39.56, -15.02, .21, .66, CLAY),
                          (49.40, -15.06, .19, .58, SLIP), (49.86, -15.04, .2, .64, CLAY)):
        vessel(k, (x, y, f), r, h, c, 'jar', rng)
    # A bench somebody has polished, and a cup left on it.
    for x in (40.75, 41.95):
        for y in (-15.14, -14.86):
            plank(k, (x, y, f+.2), (.07, .06, .40), DARK, .004)
    plank(k, (41.35, -15.0, f+.425), (1.52, .37, .05), HONEY, .008)
    vessel(k, (41.78, -15.03, f+.45), .036, .075, GLAZE, 'cup', rng)
    folded(k, (40.92, -15.0, f+.45), (.34, .27, .03), 2, (RUST, INDIGO), rng)
    # Long bolts stood up against the stone.
    for i, c in enumerate((INDIGO, OCHRE, SEA, RUST, CREAM)):
        start = len(k.parts)
        x = 50.62+.155*i
        turned(k, (x, -14.93, f), (0, -.19, 1), [(0, .058), (.006, .062), (1.24, .062), (1.246, .058)], c, 22)
        rod(k, (x, -14.93-.236, f+1.236), (x, -14.93-.243, f+1.275), .012, OAK, 10)
        for p, _, _, _, col in k.parts[start:start+1]:
            col[:, :3] *= (.93+.1*np.sin(9*p[:, 2]+i))[:, None]


def flame(glow, at, tall, wide, oil, beat, lean=(0., 0.)):
    """One flame from its wick: full low down, drawn in to a thread at the tip."""
    h = np.linspace(0, 1, 27)
    # Gathered at the wick, a round belly a third of the way up, then hollowing
    # in to a drawn-out tip.
    r = wide*PchipInterpolator([0, .05, .15, .29, .44, .60, .76, .90, 1.], [.24, .46, .83, 1., .86, .55, .27, .10, .012])(h)
    start = len(glow.parts)
    turned(glow, at, Z, np.c_[h*tall, r], SLIP, 20)
    for p, _, _, part, c in glow.parts[start:]:
        up = np.clip((p[:, 2]-at[2])/tall, 0, 1)
        # It bends one way and the tip comes part of the way back.
        bow = up**2*(1.75-.95*up)
        p[:, 0] += lean[0]*bow
        p[:, 1] += lean[1]*bow
        part[:] = np.c_[np.ones_like(up), up]
        c[:] = np.r_[(1., .43, .09) if oil else (.80, .92, 1.), beat]


def glass(glow, start, oil, wicks):
    """What lamp_bowl.hlsl needs of each piece of glass: how high it stands
    between foot and lip, and how near the nearest flame is."""
    wicks = np.asarray(wicks, float)
    z = np.concatenate([p[:, 2] for p, *_ in glow.parts[start:]])
    low, high = z.min(), z.max()
    for p, _, _, part, c in glow.parts[start:]:
        near = np.min([np.linalg.norm(p-w, axis=1) for w in wicks], axis=0)
        part[:] = np.c_[.45*np.exp(-(near/.060)**2), (p[:, 2]-low)/(high-low)]
        c[:] = np.r_[(1., .43, .09) if oil else (.80, .92, 1.), .22]


HOOD = [(0, .172), (.004, .176), (.03, .148), (.062, .082), (.078, .03), (.094, .022), (.094, .012),
        (.070, .024), (.054, .074), (.024, .142), (.002, .166)]


def shades(k):
    """The seven pendant hoods alone, never drawn, only to throw their shadow.
    With the fittings in it the rim and wires lay a ring across the floor."""
    for x, y, z in LAMPS:
        turned(k, (x, y, z+.075), Z, HOOD, IRON, 36, True)


def pendants(k, glow, fire):
    for i, (x, y, z) in enumerate(LAMPS):
        rod(k, (x, y, z+.15), (x, y, CEILING+.02), .0075, IRON, 10)
        turned(k, (x, y, CEILING-.026), Z, [(0, .018), (.004, .05), (.02, .06), (.03, .06)], IRON, 22)
        # Beaten hood above the source, open below; it never shades the floor.
        turned(k, (x, y, z+.075), Z, HOOD, (COPPER, IRON)[i % 2], 36, True)
        for a in np.arange(3)*2.0944+.4:
            c, s = np.cos(a), np.sin(a)
            rod(k, (x+.1*c, y+.1*s, z+.105), (x+.0725*c, y+.0725*s, z-.034), .003, IRON, 6)
            # Wick tubes stand in the oil, one under each flame.
            rod(k, (x+.030*np.cos(a+1.05), y+.030*np.sin(a+1.05), z-.050), (x+.030*np.cos(a+1.05), y+.030*np.sin(a+1.05), z-.008), .0034, COPPER, 8)
        # The rim is low: people see these from below, and it must not hide the fire.
        band(k, (x, y, z-.034), Z, .0745, .003, .007, COPPER, 36)
        start = len(glow.parts)
        turned(glow, (x, y, z), Z, [(-.066, .0002), (-.0658, .010), (-.0648, .022), (-.0632, .032), (-.0610, .042), (-.0581, .050), (-.0545, .057), (-.0503, .0628), (-.0455, .067), (-.0400, .0700), (-.034, .0715), (-.034, .069),
                                    (-.0440, .0645), (-.0480, .004)], SLIP, 36)
        turns = np.arange(3)*2.0944+1.45
        wicks = [(x+.030*np.cos(a), y+.030*np.sin(a), z-.030) for a in turns]
        glass(glow, start, OIL[i], wicks)
        # No two wicks are trimmed alike. The tallest reaches the lamp's height.
        for j, a in enumerate(turns):
            tall = (.076, .056, .065)[(j+i) % 3]
            flame(fire, np.array([x+.030*np.cos(a), y+.030*np.sin(a), z-.010]), tall, (.0112, .0096, .0104)[(j+i) % 3], OIL[i],
                  (.137*i+.31*j+.05) % 1, (.0065*np.cos(2.3*i+2.1*j), .0065*np.sin(1.7*i+2.6*j)))


def lantern(k, glow, fire, at):
    """Three wires, a tin cap and an open oil cup with its flame, on a turned foot."""
    x, y, z, top = at
    tall = z-.064-top
    turned(k, (x, y, top), Z, [(0, .0015), (0, .052), (.005, .055), (.012, .050), (.022, .022), (.040, .011), (.5*tall, .0085),
                               (.5*tall+.010, .014), (.5*tall+.020, .0085), (tall-.014, .010), (tall, .020)], COPPER, 30)
    t = np.linspace(0, np.pi, 11)
    bend(k, [(x+.020*np.cos(u), y, z+.116+.026*np.sin(u)) for u in t], .0019, IRON, 24, 6)
    turned(k, (x, y, z+.052), Z, [(0, .062), (.003, .066), (.016, .058), (.040, .026), (.052, .014), (.066, .006), (.066, .003), (.05, .009),
                                 (.036, .022), (.013, .053), (.002, .060)], IRON, 26, True)
    turned(k, (x, y, z-.066), Z, [(0, .012), (.004, .026), (.012, .028), (.016, .020)], IRON, 20)
    for a in np.arange(3)*2.0944+1.1:
        c, s = np.cos(a), np.sin(a)
        rod(k, (x+.052*c, y+.052*s, z+.055), (x+.026*c, y+.026*s, z-.056), .0018, IRON, 6)
    start = len(glow.parts)
    turned(glow, (x, y, z), Z, [(-.046, .010), (-.045, .019), (-.038, .027), (-.026, .033), (-.014, .035), (-.013, .033),
                                (-.024, .030), (-.027, .004)], SLIP, 28)
    glass(glow, start, True, [(x, y, z-.010)])
    flame(fire, np.array([x, y, z-.018]), .058, .0088, True, (x*.37) % 1, (.004, -.002))
    rod(k, (x, y, z-.027), (x, y, z-.013), .0016, IRON, 6)
    turned(k, (x, y, z-.030), Z, [(0, .010), (.003, .012), (.010, .006), (.011, .002)], COPPER, 14)


def build(lib):
    stock, hoods, glow, fire = Smooth(), Smooth(), Smooth(), Smooth()
    canvas = []
    counters(stock, canvas)
    rests(stock)
    racks(stock)
    storage(stock)
    pendants(hoods, glow, fire)
    for at in LANTERNS:
        lantern(hoods, glow, fire, at)
    stock.write(lib, 'SM_MarketStock')
    awnings(lib, canvas)
    hoods.write(lib, 'SM_MarketHood')
    shade = Smooth()
    shades(shade)
    shade.write(lib, 'SM_LampShade')
    loose = Smooth()
    guava(loose, np.zeros(3), .97*GUAVA/.060, np.random.default_rng(640))
    loose.write(lib, 'SM_Guava')
    shaders = Path(__file__).parent/'shaders'
    source = lambda n: (shaders/n).read_text(encoding='ascii')
    lib.material('M_MarketBowl',
                 block('Lamp glass', source('lamp_bowl.hlsl'), 'Albedo Glow Rough Spec', Tint='Vertex', Part='UV1', Out='VN', Look='Eye'))
    lib.material('M_MarketFlame',
                 block('Burning oil and gas', source('flame.hlsl'), 'Glow', Tint='Vertex', Part='UV1', Out='VN', Look='Eye'),
                 block('Draught in the hall', source('draught.hlsl'), 'Bend', Part='UV1', Beat='Alpha', Clock='Time'), kind='flame')
    glow.write(lib, 'SM_MarketGlow', mat='M_MarketBowl')
    fire.write(lib, 'SM_MarketFire', mat='M_MarketFlame')
    water = Smooth()
    jar(water)
    water.write(lib, 'SM_WaterJar')


if __name__ == '__main__':
    out = Assets(sys.argv[1])
    build(out)
    out.commit()
