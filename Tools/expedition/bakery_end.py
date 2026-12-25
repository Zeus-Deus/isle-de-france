"""The bakery end of Glass Row: what stands about where people work. Hall metres.

The street's last bay was bare stone from the stair to the oven. The bench by the
north wall is the morning's bread waiting for its carrier, and the slate over it
says who it is for: a row for each trade in the market, five strokes to a bundle.
Fuel, flour and aprons are in the bakehouse behind. Nothing stands in a walking
strip (GlassRow.h); the walls are the ones glass_row.py lays.
"""
from pathlib import Path
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets, block, mesh
import drape
from hearth_stock import X, Y, Z, OAK, DARK, HONEY, IRON, plank, turned, rod, band, bend
from market_stock import CREAM, INDIGO, SACK, WICKER, Smooth, crate, folded

FLOOR = .321
NORTH, EAST, WEST, BACK = -10.790, 101.940, 96.149, -16.270
FLOUR = ('e2d8c0', .93, .0, .40)
SLATE = ('2b3033', .62, .0, .35)
CHALK = ('d9d8cf', .95, .0, .30)
BARK = ('4a3a30', .93, .0, .95)
SPLIT = ('a4683f', .84, .0, .80)
STRAW = ('b08d4e', .86, .0, .75)
BAKED = ('8f5122', .86, .0, .40)
DULL = ('a89a7c', .93, .0, .85)
# Trade by trade down the slate, and what each is owed this morning.
OWED = (('fruit', 7), ('skein', 4), ('pan', 9), ('page', 3), ('jar', 6))
SLATE_AT, SLATE_SIZE = (101.16, 1.66), (.78, .74)


def stroke(k, path, wide, rng, y):
    """One chalk line on the slate: uneven, thin at the ends, skipping the grain."""
    path = np.asarray(path, float)
    n = max(4, int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum()/.006))
    s = np.linspace(0, 1, n)
    walk = np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    line = np.stack([np.interp(s*walk[-1], walk, path[:, i]) for i in (0, 1)], -1)
    line += .0009*np.cumsum(rng.normal(size=line.shape), 0)/np.sqrt(n)
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    side = np.stack((-way[:, 1], way[:, 0]), -1)
    half = .5*wide*rng.uniform(.55, 1.15, n)*np.minimum(1, 6*np.minimum(s, 1-s)+.45)
    p = np.stack((line-side*half[:, None], line+side*half[:, None]), 1)
    p = np.stack((p[..., 0], np.full(p.shape[:2], y), p[..., 1]), -1)
    keep = rng.random(n-1) > .07
    i = np.flatnonzero(keep)*2
    t = np.concatenate((np.stack((i, i+1, i+3), -1), np.stack((i, i+3, i+2), -1)))
    q = p.reshape(-1, 3)
    way = np.cross(q[t[:, 1]]-q[t[:, 0]], q[t[:, 2]]-q[t[:, 0]])[:, 1]
    t[way > 0] = t[way > 0][:, [0, 2, 1]]
    k.add(q, t, CHALK, q[:, [0, 2]]*8, np.repeat(rng.uniform(.62, 1.05, n), 2))


def sign(name):
    a = np.linspace(0, 2*np.pi, 15)
    ring = lambda r, x=0., z=0., t=1.: np.stack((x+r*np.cos(a), z+t*r*np.sin(a)), -1)
    if name == 'fruit':
        return [ring(.021, 0, -.004), [(0, .017), (.004, .029)], [(.004, .027), (.018, .031)]]
    if name == 'skein':
        return [ring(.012, 0, 0, 2.2), ring(.020, 0, 0, 1.35), [(-.017, .001), (.017, -.002)]]
    if name == 'pan':
        return [ring(.017, -.010), [(.007, .002), (.036, .010)]]
    if name == 'page':
        return [[(-.017, -.023), (-.017, .023), (.017, .023), (.017, -.023), (-.017, -.023)], [(-.010, .010), (.010, .010)], [(-.010, 0), (.008, 0)]]
    return [[(-.009, .024), (-.008, .012), (-.019, 0), (-.015, -.023), (.015, -.023), (.019, 0), (.008, .012), (.009, .024)], [(-.012, .024), (.012, .024)]]


def slate(k, rng):
    (x, z), (w, h) = SLATE_AT, SLATE_SIZE
    y = NORTH-.031
    plank(k, (x, NORTH-.012, z), (w-.02, .022, h-.02), DARK, .003)
    # The face, greyed where a sleeve has gone over yesterday's count.
    u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 84), indexing='ij')
    p = np.stack((x+(u-.5)*(w-.03), np.full(u.shape, y), z+(v-.5)*(h-.03)), -1)
    haze = np.zeros(u.shape)
    for _ in range(16):
        a, b, turn = rng.uniform(.1, .95), rng.uniform(.05, .95), rng.uniform(-.5, .5)
        s, t = (u-a)*np.cos(turn)+(v-b)*np.sin(turn), -(u-a)*np.sin(turn)+(v-b)*np.cos(turn)
        haze += rng.uniform(.2, .8)*np.exp(-(s/.20)**2-(t/.035)**2)
    f = mesh.grid(*u.shape)
    q = p.reshape(-1, 3)
    if np.cross(q[f[0, 1]]-q[f[0, 0]], q[f[0, 2]]-q[f[0, 0]])[1] > 0:
        f = f[:, [0, 2, 1]]
    k.add(p, f, SLATE, np.stack((u, v), -1)*4, 1+1.5*np.clip(haze, 0, 1)+.05*rng.normal(size=u.shape))
    for s in (-1, 1):
        plank(k, (x, NORTH-.022, z+s*(h/2-.014)), (w+.036, .044, .046), OAK, .004)
        plank(k, (x+s*(w/2-.005), NORTH-.022, z), (.046, .042, h-.07), OAK, .004)
        # An eye in the frame, and the cord up to the one nail.
        turned(k, (x+s*.29, NORTH-.046, z+h/2-.014), -Y, [(0, .009), (.003, .008), (.006, .003)], IRON, 12)
        bend(k, [(x+s*.29, NORTH-.049, z+h/2-.012), (x+s*.15, NORTH-.034, z+h/2+.063), (x+s*.006, NORTH-.026, z+h/2+.142)], .0026, ('9b8356', .92, .0, .95), 7, 5)
    rod(k, (x, NORTH-.001, z+h/2+.138), (x, NORTH-.052, z+h/2+.146), .0055, IRON, 10)
    face = y-.0012
    rows = z+h/2-.115-np.arange(len(OWED))*.118
    for (name, count), top in zip(OWED, rows):
        for part in sign(name):
            stroke(k, np.asarray(part)*1.25+[x-w/2+.092, top], .0050, rng, face)
        at = x-w/2+.185
        for i in range(count):
            if i % 5 == 4:
                stroke(k, [(at-.096, top-.026+rng.uniform(-.004, .004)), (at-.004, top+.024+rng.uniform(-.004, .004))], .0056, rng, face-.0004)
                at += .036
                continue
            lean = rng.uniform(-.006, .006)
            stroke(k, [(at+lean, top+.031+rng.uniform(-.004, .004)), (at-lean, top-.031+rng.uniform(-.004, .004))], .0056, rng, face)
            at += .024+rng.uniform(-.003, .003)
        if count == 9:
            # This one has gone out.
            stroke(k, [(x-w/2+.165, top-.004), (x+w/2-.18, top+.006)], .0060, rng, face-.0006)
    # A ledge, two ends of chalk and the rag.
    plank(k, (x, NORTH-.052, z-h/2-.030), (w*.86, .100, .018), OAK, .003)
    for a, b, turn in ((.12, .046, 14), (.20, .028, -31)):
        n = len(k.parts)
        rod(k, (x+a, NORTH-.060, z-h/2-.0155), (x+a+b, NORTH-.060, z-h/2-.0155), .0052, CHALK, 9)
        k.turn(np.array([x+a, NORTH-.060, z-h/2-.0155]), (0, 0, turn), n)
    folded(k, (x-.20, NORTH-.054, z-h/2-.021), (.13, .075, .010), 2, (CREAM, INDIGO), rng)


def sheet(k, p, flat, color, tone):
    """Both faces of a settled cloth, two millimetres apart."""
    n = drape.normals(p)
    f = mesh.grid(*p.shape[:2])
    for side in (1, -1):
        k.add(p+.0011*side*n, f if side > 0 else f[:, [0, 2, 1]], color, flat*7, tone)


def apron(k, peg, wide, long, color, rng):
    """On its neck strap, with two ties hanging from the waist."""
    peg = np.asarray(peg, float)
    p, flat, moving = drape.apron(peg, WEST, wide, long, rng)
    assert moving < .05 and drape.stretch(p, flat)[1] < 1.12, ('an apron swinging or drawn out', moving, drape.stretch(p, flat))
    nx, ny = p.shape[:2]
    u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, ny), indexing='ij')
    ph = rng.uniform(0, 6)
    used = np.exp(-((u+.1)/.5)**2-((v-.52)/.17)**2)*(.65+.35*np.sin(19*u+23*v+ph))
    hem = np.where((v > .972) | (np.abs(u) > .965) | (v < .025), .82, 1.)
    sheet(k, p, flat, color, (hem*(1-.22*used)).clip(.5, 1.1))
    waist = int(np.searchsorted(flat[0, :, 1], .33))
    for q, i in ((-1, 0), (1, nx-1)):
        c = p[i, 0]
        bend(k, [peg+[0, .006*q, .012], .5*(peg+c)+[.004, .006*q, 0], c+[.001, 0, -.012]], .0042, color, 7, 6)
        w, g = p[i, waist], rng.uniform(-.012, .012)
        bend(k, [w, w+[.008, .010*q, -.05], w+[.010, .008*q+g, -.18], w+[.008, .012*q+g, -rng.uniform(.27, .36)]], .0034, color, 7, 6)


def towel(k, peg, wide, long, color, rng):
    peg = np.asarray(peg, float)
    p, flat, moving = drape.towel(peg, WEST, wide, long, rng)
    assert moving < .05 and drape.stretch(p, flat)[1] < 1.12, ('a towel swinging or drawn out', moving, drape.stretch(p, flat))
    v = flat[..., 1]/long
    sheet(k, p, flat, color, np.where((np.abs(v-.90) < .018) | (np.abs(v-.85) < .007), 2.6, 1.))
    top = p[p.shape[0]//2, 0]
    for q in (-1, 1):
        bend(k, [peg+[0, .004*q, .012], .5*(peg+top)+[.002, .009*q, 0], top+[0, .010*q, -.006]], .0026, color, 6, 5)


def shell(k, p, color, uv, tone, away):
    """A closed grid, faces turned from the point `away`."""
    p = p.copy()
    p[:, -1] = p[:, 0]
    f = mesh.grid(*p.shape[:2])
    q = p.reshape(-1, 3)
    way = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])
    if (way*(q[f].mean(1)-away)).sum() < 0:
        f = f[:, [0, 2, 1]]
    tone = np.broadcast_to(tone, p.shape[:2]).copy()
    tone[:, -1] = tone[:, 0]
    k.add(p, f, color, uv, tone)


def bag(k, cloth, at, r, h, rng, fill=None):
    """Coarse cloth with weight in it: a slumped foot, a neck pulled in by cord."""
    at = np.asarray(at, float)
    ph = rng.uniform(0, 6, 8)
    a = np.linspace(0, 2*np.pi, 73)
    top = .80 if fill else 1.
    # Height up the bag, radius there.
    line = np.array([(0, .60), (.015, .84), (.06, .98), (.18, 1.06), (.36, 1.04), (.54, .96), (.68, .83), (.77, .62), (.825, .36), (.85, .215),
                     (.875, .20), (.90, .25), (.95, .38), (.985, .42), (.99, .34), (.965, .20), (.95, .02)]) if not fill else np.array(
        [(0, .62), (.015, .86), (.06, 1.0), (.2, 1.08), (.45, 1.05), (.7, .98), (.86, .94), (.93, 1.01), (.975, 1.06), (1., 1.0), (.985, .91), (.94, .885), (.86, .88)])
    walk = np.r_[0, np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()]
    s = np.linspace(0, walk[-1], 54)
    from scipy.interpolate import PchipInterpolator
    z, rad = PchipInterpolator(walk, line)(s).T
    zz, aa = np.meshgrid(z, a, indexing='ij')
    rr = np.broadcast_to(rad[:, None], zz.shape)
    # Pleats run up into the tie and die out over the full belly.
    pull = np.exp(-((zz-.86)/.13)**2) if not fill else .25*np.exp(-((zz-.95)/.10)**2)
    pleat = np.abs(np.sin(5.5*aa+ph[0]+.7*np.sin(2*aa+ph[1])))-.6+.4*np.sin(17*aa+ph[2])
    belly = .050*np.sin(2*aa+ph[3])+.034*np.sin(3*aa+ph[4]+2*zz)+.020*np.sin(5*aa+ph[5]-5*zz)
    crease = .018*np.sin(9*zz+2.2*np.sin(aa+ph[6])+ph[7])*np.exp(-((zz-.10)/.12)**2)
    rho = r*rr*(1+belly*np.minimum(1, 4*(1-zz)+.15)+.20*pull*pleat+crease)
    lean = .05*r*zz**2
    p = np.stack((at[0]+rho*np.cos(aa)+lean*np.cos(ph[0]), at[1]+rho*np.sin(aa)+lean*np.sin(ph[0]), at[2]+h*zz*top), -1)
    if fill:
        lip = np.clip((zz-.72)/.28, 0, 1)
        slump = .55*np.sin(aa+ph[0])+.30*np.sin(3*aa+ph[1])+.22*np.sin(7*aa+ph[2])
        p[..., 2] += .050*lip*slump
        p[..., :2] += (.022*lip*np.sin(4*aa+ph[4]))[..., None]*np.stack((np.cos(aa), np.sin(aa)), -1)
    p[0, :, 2] = at[2]
    weave = 1+.05*np.sin(90*aa)*np.sin(210*zz)+.05*rng.normal(size=zz.shape)
    dirt = 1-.30*np.exp(-zz/.07)-.16*pull*(pleat < -.2)
    seam = np.where(np.abs(np.angle(np.exp(1j*(aa-ph[6])))) < .035, .72, 1.)
    shell(cloth, p, SACK, np.stack((aa*r*7, zz*h*7), -1), weave*dirt*seam, at+[0, 0, .45*h])
    if not fill:
        for i, hz in enumerate((.862, .874, .886)):
            c = at+[lean[0, 0]*0+.04*r*np.cos(ph[0]), .04*r*np.sin(ph[0]), h*hz]
            t = np.linspace(0, 2*np.pi, 21)
            bend(k, [c+[.248*r*np.cos(u), .248*r*np.sin(u), .0015*np.sin(u+i)] for u in t], .0042, STRAW, 7, 2)
        c = at+[.285*r, 0, h*.872]
        for g in (-1, 1):
            bend(k, [c, c+[.03, g*.012, -.012], c+[.036, g*.020, -.055], c+[.030+.01*g, g*.024, -.10]], .0026, STRAW, 6, 5)
        return
    u, a = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 2*np.pi, 61), indexing='ij')
    lump = sum(rng.uniform(-.012, .020)*np.exp(-((u*np.cos(a)-x)/.26)**2-((u*np.sin(a)-y)/.26)**2) for x, y in rng.uniform(-.8, .8, (14, 2)))
    scoop = -.045*np.exp(-((u*np.cos(a)-.25)/.28)**2-((u*np.sin(a)+.2)/.22)**2)
    p = np.stack((at[0]+.90*r*u*np.cos(a), at[1]+.90*r*u*np.sin(a), at[2]+h*top*.80+.050*(1-u*u)+lump+scoop), -1)
    p[0] = p[0].mean(0)
    f = mesh.grid(*u.shape)
    p[:, -1] = p[:, 0]
    q = p.reshape(-1, 3)
    if np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])[:, 2].sum() < 0:
        f = f[:, [0, 2, 1]]
    tone = .90+.05*rng.normal(size=u.shape)
    tone[:, -1] = tone[:, 0]
    k.add(p, f, fill, np.stack((u*np.cos(a), u*np.sin(a)), -1)*r*9, tone.clip(.7, 1.05))


def woven(k, at, r, h, rng, color=WICKER):
    """Willow: weavers going in front of one stake and behind the next."""
    at = np.asarray(at, float)
    stakes, rows = 22, max(7, round(h/.0150))
    a = np.linspace(0, 2*np.pi, stakes*4+1)
    v = np.linspace(0, 1, rows*4+1)
    vv, aa = np.meshgrid(v, a, indexing='ij')
    row = np.minimum(np.floor(vv*rows), rows-1)
    bulge = np.sqrt(np.clip(1-(2*(vv*rows-row)-1)**2, 0, 1))
    base = r*(.80+.20*vv**.7)
    over = np.cos(.5*stakes*aa+np.pi*row)
    tones = rng.uniform(.70, 1.18, rows+1)[row.astype(int)]
    for face_, side in ((1, 0.), (-1, -.0095)):
        rho = base+side+face_*(.0036*bulge+.0030*over*bulge)
        p = np.stack((at[0]+rho*np.cos(aa), at[1]+rho*np.sin(aa), at[2]+h*vv+.0012*np.sin(3*aa+row)), -1)
        tone = tones*(.52+.48*bulge)*(.88+.12*face_*over)*(1. if face_ > 0 else .62)
        shell(k, p, color, np.stack((aa*r*9, vv*h*40), -1), tone, at+[0, 0, .5*h] if face_ > 0 else at+[0, 0, .5*h])
        if face_ < 0:
            q, f, *rest = k.parts[-1]
            k.parts[-1] = (q, f[:, [0, 2, 1]], *rest)
    rod(k, at+.004*Z, at+.014*Z, r*.80, color, 30)
    # The border is plaited: two canes wound round one another.
    t = np.linspace(0, 2*np.pi, 73)
    for g in (0, np.pi):
        w = 18*t+g
        path = [at+[(r-.003+.0055*np.cos(b))*np.cos(c), (r-.003+.0055*np.cos(b))*np.sin(c), h+.003+.0055*np.sin(b)] for b, c in zip(w, t)]
        bend(k, path, .0048, color, 6, 2)


def batard(k, at, long, wide, yaw, rng, tip=0.):
    """A loaf slashed three times: the crust lifts along each cut and the crumb shows."""
    at = np.asarray(at, float)
    n = len(k.parts)
    u, a = np.meshgrid(np.linspace(-1, 1, 45), np.linspace(0, 2*np.pi, 25), indexing='ij')
    body = np.maximum(.004, (1-np.abs(u)**2.6))**.62
    ph = rng.uniform(0, 6, 3)
    y, z = .5*wide*body*np.cos(a), .5*wide*body*np.sin(a)
    z = np.where(z < 0, z*.50, z*.92)
    x = .5*long*u
    up = np.clip(np.sin(a), 0, 1)
    cut = np.zeros(u.shape)
    lift = np.zeros(u.shape)
    for c in (-.46, .02, .48):
        d = (u-c)*long*.5-.42*y
        cut = np.maximum(cut, np.exp(-(d/.0060)**2)*np.clip(1.6*up-.35, 0, 1))
        lift = np.maximum(lift, np.exp(-((d-.0095)/.0045)**2)*np.clip(1.6*up-.45, 0, 1))
    z = z-.0065*cut+.0042*lift+.0016*np.sin(37*x/long+ph[0])*up
    p = np.stack((x, y, z+.25*wide*.98), -1)
    flour = np.clip(np.sin(9*u+ph[1])*np.sin(3*a+ph[2])+.25*rng.normal(size=u.shape), 0, 1)*up
    tone = .78+.32*up+.10*np.sin(5*u+ph[0])+1.35*cut-.30*lift+.55*flour*(1-cut)
    shell(k, p, BAKED, np.stack((x*9, a), -1), tone.clip(.4, 2.6), np.array([0, 0, .25*wide]))
    k.turn(np.zeros(3), (0, tip, 0), n)
    k.turn(np.zeros(3), (0, 0, yaw), n)
    for q, *_ in k.parts[n:]:
        q += at


def rail(k, wall, a, b, z, pegs, out):
    """A board on the wall with turned pegs, in from a to b along it."""
    out = np.array([out[0], out[1], 0.])
    along = np.abs(np.array([out[1], out[0], 0.]))
    mid = wall+along*(a+b)/2+out*.012+Z*z
    plank(k, mid, np.where(along > 0, b-a, np.where(np.abs(out) > 0, .024, .085)), OAK, .005)
    for s in pegs:
        at = wall+along*s+out*.022+Z*(z-.004)
        turned(k, at, out+.24*Z, [(0, .0115), (.050, .0095), (.064, .0135), (.074, .0125), (.079, .006)], HONEY, 14)
    for s in (a+.07, b-.07):
        turned(k, wall+along*s+out*.024+Z*z, out, [(0, .009), (.002, .0085), (.0032, .004)], IRON, 12)


def billet(k, x, z, r, length, turn, kind, rng):
    """Split filao, ends to the room: bark on the round, pale where it was cleft."""
    if kind == 'round':
        a = np.linspace(0, 2*np.pi, 23)[:-1]
        edge, bark = np.stack((np.cos(a), np.sin(a)), -1)*.94, np.ones(22, bool)
    else:
        reach = np.pi if kind == 'half' else np.pi/2
        a = np.linspace(0, reach, 13)
        arc = np.stack((np.cos(a), np.sin(a)), -1)*(1. if kind == 'half' else 1.42)
        n = 6
        back = np.linspace(arc[-1], arc[0], 2*n+1)[1:-1] if kind == 'half' else np.vstack((np.linspace(arc[-1], (0, 0), n+1)[1:], np.linspace((0, 0), arc[0], n+1)[1:-1]))
        edge = np.vstack((arc, back))
        edge = edge-(edge.max(0)+edge.min(0))/2
        bark = np.r_[np.ones(len(arc), bool), np.zeros(len(back), bool)]
    edge = edge*(1+rng.normal(0, .016, len(edge)))[:, None]
    c, s = np.cos(turn), np.sin(turn)
    edge = r*edge@np.array([[c, s], [-s, c]])
    y = np.linspace(BACK+.014+rng.uniform(0, .02), BACK+.014+length, 7)
    shake = np.cumsum(rng.normal(0, .0016, (7, 2)), 0)
    ring = np.stack([np.column_stack((x+edge[:, 0]+d[0], np.full(len(edge), h), z+edge[:, 1]+d[1])) for h, d in zip(y, shake)])
    n = len(edge)
    ring += rng.normal(0, .0005, ring.shape)*[1, 0, 1]
    loop = np.concatenate((ring, ring[:, :1]), 1)
    f = mesh.grid(7, n+1)
    q = loop.reshape(-1, 3)
    mid = q[f].mean(1)-[x, 0, z]
    way = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])
    if (way*mid*[1, 0, 1]).sum() < 0:
        f = f[:, [0, 2, 1]]
    col = np.where(np.r_[bark, bark[:1]][None, :, None], 1, 0)*np.ones((7, 1, 1))
    uv = np.stack(np.broadcast_arrays(np.linspace(0, 1, n+1)[None]*3, y[:, None]*4), -1)
    grain = rng.uniform(.72, 1.18, n+1)
    grain[-1] = grain[0]
    from hearth_stock import srgb
    tone = rng.uniform(.8, 1.15)
    rgb = (col*srgb(BARK[0])+(1-col)*srgb(SPLIT[0]))*tone*grain[None, :, None]
    c4 = np.concatenate((rgb, col*BARK[1]+(1-col)*SPLIT[1]), -1).reshape(-1, 4)
    aux = np.concatenate((col*0, col*BARK[3]+(1-col)*SPLIT[3]), -1).reshape(-1, 2)
    k.add(q, f, (c4, aux), uv)
    # Sawn end with its rings, a check or two and a dark rim of bark.
    end, m = ring[-1], 7
    heart = end.mean(0)
    g = np.linspace(0, 1, m)[:, None, None]
    disk = heart+(end-heart)*g+np.array([0, .0016, 0])*np.sin(g*3)
    disk = np.concatenate((disk, disk[:, :1]), 1)
    f = mesh.grid(m, n+1)
    q = disk.reshape(-1, 3)
    way = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])[:, 1].sum()
    if way < 0:
        f = f[:, [0, 2, 1]]
    shade = (.80+.20*np.sin(np.linspace(0, 1, m)*19)[:, None]+rng.uniform(-.13, .13, n+1)[None])*tone
    shade[-1] *= .5
    shade[:, -1] = shade[:, 0]
    k.add(q, f, SPLIT, q[:, [0, 2]]*9, np.clip(shade, .3, 1.3))


def woodpile(k, a, b, high, rng):
    """Billets dropped one by one between two irons; each rolls to the lowest gap."""
    placed, base = [], FLOOR+.024
    for _ in range(400):
        r = rng.uniform(.036, .058)
        x = np.linspace(a+r+.012, b-r-.012, 240)
        z = np.full(len(x), base+r)
        for u, v, s in placed:
            d = (r+s)**2-(x-u)**2
            z = np.maximum(z, np.where(d > 0, v+np.sqrt(np.maximum(d, 0)), 0))
        z = z+rng.uniform(0, .008, len(x))
        i = z.argmin()
        if z[i]+r > FLOOR+high:
            break
        placed.append((x[i], z[i], r))
    for x, z, r in placed:
        billet(k, x, z, r*1.05, rng.uniform(.29, .365), rng.uniform(0, 6.28), ('round', 'half', 'quarter', 'quarter')[rng.integers(4)], rng)
    for x in (a, b):
        rod(k, (x, BACK+.25, FLOOR), (x, BACK+.25, FLOOR+high+.10), .013, IRON, 12)
        rod(k, (x, BACK+.07, FLOOR), (x, BACK+.07, FLOOR+high+.10), .013, IRON, 12)
        rod(k, (x, BACK+.02, FLOOR+.012), (x, BACK+.29, FLOOR+.012), .010, IRON, 12)
    # The two bars they lie on, clear of the wet floor.
    for y in (BACK+.07, BACK+.25):
        rod(k, (a, y, FLOOR+.012), (b, y, FLOOR+.012), .011, IRON, 12)
    return placed


def broom(k, foot, top, rng):
    foot, top = np.asarray(foot, float), np.asarray(top, float)
    up = (top-foot)/np.linalg.norm(top-foot)
    neck = foot+up*.40
    rod(k, neck-up*.07, top, .0115, HONEY, 14)
    side = np.cross(up, X)
    side /= np.linalg.norm(side)
    flat = np.cross(side, up)
    for i in range(170):
        a, d = rng.uniform(0, 2*np.pi), np.sqrt(rng.random())
        s, t = d*np.cos(a), d*np.sin(a)
        root = neck+side*.019*s+flat*.016*t+up*rng.uniform(-.02, .05)
        tip = foot+side*.115*s+flat*.034*t+up*rng.uniform(.0, .045)
        tip[2] = max(tip[2], FLOOR+.003)
        mid = .5*(root+tip)+side*.018*s+flat*.008*t
        n = len(k.parts)
        bend(k, [root, mid, tip], rng.uniform(.0011, .0019), STRAW, 5, 4)
        for *_, c in k.parts[n:]:
            c[:, :3] *= rng.uniform(.62, 1.2)
    for h in (.0, .028, .056):
        turned(k, neck+up*(h-.030), up, [(0, .0225), (.004, .0245), (.008, .0225)], INDIGO, 16)


def bench(k, c, rng):
    """The bread that is waiting for whoever carries it round."""
    a, b, top, y = 99.02, 100.62, FLOOR+.455, NORTH-.166
    for off in (-.077, .077):
        plank(k, ((a+b)/2, y+off, top-.018), (b-a, .147, .036), HONEY, .006)
    for x in (a+.16, b-.16):
        plank(k, (x, y, FLOOR+.209), (.045, .26, .419), OAK, .005)
        plank(k, (x, y, top-.050), (.060, .285, .028), DARK, .004)
    plank(k, ((a+b)/2, y, FLOOR+.15), (b-a-.30, .055, .026), OAK, .004)
    for i, x in enumerate((99.21, 99.565, 99.93, 100.275)):
        r, h = (.128, .124, .130, .124)[i], (.13, .15, .12, .14)[i]
        woven(k, (x, y, top), r, h, rng)
        if i in (0, 3):
            # Stood on end round the rim, as they go out, one laid across.
            for j in range(4):
                g = 1.571*j+i
                batard(k, (x+.060*np.cos(g), y+.060*np.sin(g), top+.090+.006*(j % 2)), .150, .062, np.degrees(g), rng, -58+6*(j % 3))
            batard(k, (x-.004, y-.006, top+.176), .146, .064, 24+50*i, rng, 5)
        elif i == 1:
            # Kept warm: a cloth thrown over and tucked in at the rim.
            p, flat, moving = drape.cover((x, y, top), r, h, top, NORTH, rng)
            assert moving < .05 and drape.stretch(p, flat)[1] < 1.12, ('the cloth is falling or drawn out', moving, drape.stretch(p, flat))
            across = np.abs(flat[..., 0])
            stripe = np.where((np.abs(across-.150) < .006) | (np.abs(across-.134) < .0025), .42, 1.)
            sheet(c, p, flat, CREAM, stripe)


def boards(k):
    """Two long proving boards stood out of the way by the end wall."""
    for i, (y, lean, tall, wide) in enumerate(((-12.30, .18, 1.72, .235), (-12.56, .25, 1.52, .22))):
        n = len(k.parts)
        # Two planks and three cleats: the cleats keep it off the dough below.
        for s in (-1, 1):
            plank(k, (0, s*(wide/4+.0008), tall/2), (.026, wide/2-.0016, tall), (HONEY, OAK)[i], .005)
        for h in (.09, .5, .91):
            plank(k, (-.022, 0, h*tall), (.022, wide-.03, .048), (OAK, HONEY)[i], .004)
        k.turn(np.zeros(3), (0, np.degrees(np.arctan2(lean, tall)), 0), n)
        for p, *_ in k.parts[n:]:
            p += [EAST-.024-lean, y, FLOOR+.006]


def crate_stack(k, rng):
    crate(k, (WEST+.235, -14.02, FLOOR), (.42, .52, .30), rng, 0)
    # Two loose boards make a lid of it, and the lid a shelf.
    for y, w in ((-14.145, .235), (-13.895, .225)):
        plank(k, (WEST+.235, y, FLOOR+.311), (.43, w, .020), (HONEY, OAK)[y > -14], .003)
    woven(k, (WEST+.230, -14.10, FLOOR+.322), .160, .15, rng)
    woven(k, (WEST+.230, -14.10, FLOOR+.362), .148, .14, rng)


def bakehouse(k, c, rng):
    for x, y, r, h, fill in ((WEST+.235, -16.005, .205, .56, None), (WEST+.235, -15.535, .195, .47, FLOUR), (WEST+.660, -16.075, .172, .50, None)):
        bag(k, c, (x, y, FLOOR), r, h, rng, fill)
    wall = np.array([WEST, 0., 0.])
    rail(k, wall, -15.20, -13.62, 1.86, (-15.02, -14.70, -14.38, -14.06, -13.80), (1, 0))
    out = np.array([1., 0.])
    apron(c, (WEST+.046, -15.02, 1.870), .56, .76, CREAM, rng)
    apron(c, (WEST+.046, -14.38, 1.870), .53, .70, SACK, rng)
    towel(c, (WEST+.046, -13.80, 1.870), .42, .58, INDIGO, rng)
    # A flour sieve on a loop, its wire bottom to the room.
    s = np.array([WEST+.034, -14.70, 1.690])
    band(k, s, X, .122, .0045, .058, HONEY, 48)
    band(k, s+.024*X, X, .1235, .0040, .010, OAK, 48)
    turned(k, s+.016*X, X, [(0, .117), (.0012, .117)], ('8d8468', .90, .0, 1.), 48)
    bend(k, [s+[.012, -.010, .120], s+[.030, -.012, .160], s+[.040, 0, .186], s+[.030, .012, .160], s+[.012, .010, .120]], .0024, DARK, 7, 5)
    broom(k, (WEST+.36, -15.18, FLOOR), (WEST+.013, -15.27, FLOOR+1.36), rng)
    crate_stack(k, rng)
    woodpile(k, 97.13, 98.36, .50, rng)


def hooks(k):
    """Three irons by the boards; a carrying rope is coiled on one."""
    for i, y in enumerate((-11.98, -11.72, -11.46)):
        turned(k, (EAST-.004, y, 1.80), -X, [(0, .021), (.005, .020), (.007, .010)], IRON, 14)
        bend(k, [(EAST-.006, y, 1.80), (EAST-.060, y, 1.797), (EAST-.083, y, 1.822), (EAST-.080, y, 1.850)], .0058, IRON, 9, 5)
    y, path = -11.72, []
    for i in range(7*12+1):
        a = i*2*np.pi/12
        turn = i/84
        path.append((EAST-.040-.020*np.sin(2.1*a)-.012*turn, y+(.082+.010*np.sin(1.7*a))*np.sin(a), 1.672+.135*np.cos(a)-.008*np.cos(.5*a)))
    bend(k, path, .0062, ('9b8356', .92, .0, .95), 8, 3)


def build(lib):
    k, c = Smooth(), Smooth()
    slate(k, np.random.default_rng(5210))
    bench(k, c, np.random.default_rng(5211))
    bakehouse(k, c, np.random.default_rng(5212))
    boards(k)
    hooks(k)
    k.write(lib, 'SM_BakeryEnd')
    shader = (Path(__file__).resolve().parent/'shaders/bakery_cloth.hlsl').read_text(encoding='ascii')
    lib.material('M_BakeryCloth', block('Washed linen and sacking', shader, 'Albedo Nrm Rough Spec', Chart='UV', Body='Vertex', Fleck='T_Patch'))
    c.write(lib, 'SM_BakeryCloth', mat='M_BakeryCloth')


if __name__ == '__main__':
    out = Assets(sys.argv[1])
    build(out)
    out.commit()
