"""Flooded service street: cut settling galleries, twin stone races and the light trap."""
from math import cos, sin, pi, ceil
from random import Random
import numpy as np
from assets import Assets, mesh


# Linear dry colour, then material selector. Dark beds and polished arrises are baked separately.
BASALT = (.066, .068, .061, .10)
BED = (.039, .043, .039, .10)
STONE = (.163, .145, .114, .30)
HONE = (.208, .187, .148, .30)
CLAY = (.308, .109, .053, .50)
SLIP = (.466, .354, .221, .70)
SILT = (.312, .255, .165, .90)
BREAKS = (31.8, 41.4, 51.)


def tint(mat, value):
    r, g, b, a = mat
    return (r*value, g*value, b*value, a)


def widths(a, b, span, r):
    count = max(1, round((b-a)/span))
    w = (b-a)/count
    left = a
    for j in range(1, count+1):
        right = b if j == count else a+(j+r(-.225, .225))*w
        yield left, right
        left = right


class Yard:
    def __init__(self, seed):
        self.r = Random(seed).uniform
        self.points, self.faces, self.dyes = [], [], []

    def loft(self, loops, mat, reverse=False, strip=False, cyclic=False):
        # Perimeter counter-clockwise looking back down the extrusion. A strip cap
        # triangulates concave saddles and hollow cheek sections without a centre fan.
        start = len(self.points)
        size = len(loops[0])
        for row in loops:
            for x, y, z, shade in row:
                self.points.append((x, y, z))
                self.dyes.append(tint(mat, shade))
        def tri(a, b, c):
            self.faces.append((a, c, b) if reverse else (a, b, c))
        for i in range(len(loops) if cyclic else len(loops)-1):
            a = start+i*size
            b = start+((i+1) % len(loops))*size
            for u in range(size):
                v = (u+1) % size
                if (u+i) % 2:
                    tri(a+u, a+v, b+u)
                    tri(b+u, a+v, b+v)
                else:
                    tri(a+u, a+v, b+v)
                    tri(a+u, b+v, b+u)
        if cyclic:
            return
        for i in (0, len(loops)-1):
            a = start+i*size
            def cap(u, v, w):
                tri(a+u, a+v, a+w) if i else tri(a+w, a+v, a+u)
            if strip:
                for j in range(size//2-1):
                    cap(j, j+1, size-2-j)
                    cap(j, size-2-j, size-1-j)
            else:
                p = np.mean(loops[i], axis=0)
                k = len(self.points)-a
                self.points.append(tuple(p[:3]))
                self.dyes.append(tint(mat, p[3]*1.07))
                for j in range(size):
                    cap(j, (j+1) % size, k)

    def finish(self, lib, name):
        p = np.asarray(self.points, np.float32)
        c = np.asarray(self.dyes, np.float32)
        t = np.asarray(self.faces, np.int32)
        # Biofilm pools in folds, not at a fictitious waterline. Ochre follows
        # the same tilted joint set across successive lifts of the raw stone.
        x, y, z = p.T
        bloom = np.clip(.46*np.sin(1.7*x-.9*y+z)+.41*np.cos(4*z+y)
                        +.36*np.sin(6*x-3*y-z)-.27, 0, .8)*(c[:, 3] < .6)
        oxide = np.maximum(0, np.cos(3*x-1.6*y+1.3*z)-.89)*5*(c[:, 3] < .2)
        c[:, :3] *= (1+bloom[:, None]*[-.52, .035, -.14]+oxide[:, None]*[.63, .09, -.12])
        # Work in the encoded positions: every local face patch has an orthogonal
        # metric chart, including the chipped ends. Blend across shallow cuts only.
        a, b, d = p[t].transpose(1, 0, 2)
        e, f = b-a, d-a
        cross = np.cross(e, f)
        fn = mesh.unit(cross)
        along = mesh.unit(e)
        uv = np.zeros((len(t), 3, 2), np.float32)
        uv[:, 1, 0] = (along*e).sum(1)
        uv[:, 2, 0] = (along*f).sum(1)
        uv[:, 2, 1] = (np.cross(fn, along)*f).sum(1)
        area = np.linalg.norm(cross, axis=1)
        avg = mesh.unit(mesh.accum(len(p), t, fn*area[:, None]**.45))[t]
        normal = fn[:, None, :]
        weight = np.clip(((avg*normal).sum(2)-.7)*3.1, 0, .68)
        n = normal+(avg-normal)*weight[:, :, None]
        ids = t.ravel()
        lib.add(name, 'M_Spillway', p[ids], np.arange(len(ids)).reshape(-1, 3),
                uv=uv.reshape(-1, 2), n=n.reshape(-1, 3), c=c[ids], nanite=False, collision=False)

    def stone(self, x, X, y, Y, z, Z, mat=STONE, wear=.055, *, angle=0, lean=0, rich=False):
        """Broken corner plan, dark skirt and asymmetric two-stage rolled upper edge."""
        r = self.r
        x, X = sorted((x, X))
        y, Y = sorted((y, Y))
        w, d, h = X-x, Y-y, Z-z
        assert min(w, d, h)>0
        m = min(w, d)
        bevel = min(wear*r(.57, 1.1), .18*m, .23*h)
        # On long thin flags do not pinch a full-length fillet into a sliver.
        if rich and m>1.0 and h<.72:
            bevel = max(bevel, min(.034, .16*h))
        tone = r(.76, 1.10)
        corners = [min(m*.26, bevel*r(1.05, 3.37)) for _ in range(8)]
        path = []
        for j, (u, v, du, dv, nx, ny, length) in enumerate((
                (0, 0, 1, 0, 0, 1, w), (w, 0, 0, 1, -1, 0, d),
                (w, d, -1, 0, 0, -1, w), (0, d, 0, -1, 1, 0, d))):
            cuts = [corners[2*j], length-corners[2*j+1]]
            if rich:
                cuts.insert(1, length*r(.35, .65))
            for s in cuts:
                path.append((u+s*du, v+s*dv, nx, ny, r(.32, 1.), r(.75, 1.36)))
        levels = [(0, .68, .47), (.47, .046, .82), (h/bevel-1, .02, .92), (h/bevel, 1.02, 1.09)]
        if rich:
            levels.insert(-1, (h/bevel-.37, .39, 1.09))
        rows = []
        for level, cut, shade in levels:
            row = []
            for u, v, nx, ny, nick, polish in path:
                q = level*bevel
                inset = bevel*(cut*polish+r(.01, .19)*nick)
                # Inset both ends of a corner together so the bevel never folds.
                a = (u-w*.5)*(1-2*inset/w)+nx*bevel*r(0, .19)
                b = (v-d*.5)*(1-2*inset/d)+ny*bevel*r(0, .19)
                top = q > h-.1*bevel
                zz = z+q-(bevel*r(0, .19)*nick if top else 0)+lean*a
                row.append(((x+X)*.5+a*cos(angle)-b*sin(angle),
                            (y+Y)*.5+b*cos(angle)+a*sin(angle), zz,
                            shade*r(.78, 1.15)*(.72+.28*nick)))
            rows.append(row)
        self.loft(rows, tint(mat, tone))

    def fill(self, x, X, y, Y, z, Z, mat=BED):
        # Continuous bedding behind the open joints.
        self.loft([[(a, b, c, k) for a, b in ((x, y), (X, y), (X, Y), (x, Y))]
                   for c, k in ((z, .54), (Z, .89))], mat)

    def shard(self, x, y, z, w, d, h, mat=BASALT, angle=0, tilt=.0, count=7):
        r = self.r
        cuts = [(i+r(-.21, .21))*2*pi/count for i in range(count)]
        radii = [r(.66, 1.03) for _ in cuts]
        rows = []
        for size, height, k in ((.74, -.72, .48), (1., -.04, .85), (.68, .69, 1.13)):
            row = []
            for a, rad in zip(cuts, radii):
                u = w*(cos(a)*rad*size+height*.14)
                v = d*sin(a)*rad*size
                row.append((x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle),
                            z+h*(height+r(-.21, .21))+u*tilt, k*r(.7, 1.14)))
            rows.append(row)
        self.loft(rows, tint(mat, r(.66, 1.14)))


def floor(yard):
    r = yard.r
    yard.fill(22, 72, -4.98, 4.98, -3.72, -3.226)
    # Transverse joints change phase between paths; flush backing below the joint.
    for y, Y in zip((-4.88, -3.35, -1.73, -.31, 1.73, 3.14), (-3.35, -1.73, -.31, 1.73, 3.14, 4.88)):
        for x, X in widths(22, 72, r(1.71, 2.64), r):
            yard.stone(x+.004, X-.004, y+.005, Y-.005, -3.48, -3.2,
                       tint(STONE, r(.53, .87)), r(.012, .032), rich=True)


def gallery(yard):
    r = yard.r
    yard.fill(22, 60.2, -9, -8.4, -3.5, 5.84)
    yard.fill(22, 60, -8.52, -4.97, .68, 5.86)
    yard.fill(22, 60, -8.53, -5.2, -3.49, -2.72)
    yard.fill(22, 60, -5.33, -4.94, -3.45, -1.35)
    for i in range(4):
        a = 22+9.6*i
        end = min(a+9.6, 60)
        for z, Z in zip((-3.38, -1.54, -.21, 1.32, 3.8), (-1.54, -.21, 1.32, 3.8, 5.8)):
            yard.stone(a, a+.84, -8.57, -4.8, z-.034, Z+.023, STONE if z<1 else BASALT, .088, rich=True)
        for k in range(3):
            x = a+.84+k*2.92
            X = min(x+2.92, end)
            h = -.67-.23*k
            yard.stone(x, x+.29, -8.49, -5.18, -2.92, h-.15, STONE, .044)
            yard.stone(x-.035, x+.325, -8.46, -5.16, h-.19, h, HONE, .045, rich=True)
            yard.stone(x+.19, X+.03, -8.47, -5.26, -2.95, -2.69, tint(SILT, .56), .048)
            yard.stone(x-.16, X, -6.14, -4.61+r(-.12, .14), .57+.018*k, 1.29, BASALT, .092, rich=True)
            for j in range(3):
                yard.shard(r(x+.5, X-.19), -8.38, -1.74, r(.39, .87), .47, 1.69, BED, .22, -.26)
        for z, Z in ((-3.4, -2.41), (-2.43, -1.58), (-1.62, -1.28)):
            for x, X in widths(a+.76, end, r(1.32, 2.5), r):
                yard.stone(x+.006, X-.006, -5.37, -4.8+(r(.012, .07) if Z==-1.28 else 0),
                           z, Z, HONE if Z==-1.28 else STONE, .064, rich=True)
    yard.fill(59.78, 60.11, -8.47, -4.76, -3.35, .88)
    yard.fill(22, 22.56, -8.51, -4.89, -3.43, .87)

def socket(yard, x, y, z, radius, depth, chipped=False):
    """Hollow fired pipe; the rolled socket grows from a darker, narrower bore."""
    r = yard.r
    rows = []
    n = 36
    # Axis toward -Y, outside toward the lip, then back down the bore.
    angles = [(i+r(-.1, .1))*2*pi/n for i in range(n)]
    chip = [r(.055, .14) if chipped and i in (3, 4, 5) else r(0, .009) for i in range(n)]
    for distance, scale, k in ((-depth, .87, .39), (-.093, .9, .7), (-.071, 1, .83),
                               (-.022, 1.025, 1.09), (0, .96, 1.35), (-.003, .78, 1.11),
                               (-.037, .72, .69), (-depth, .66, .18)):
        row = []
        for i, a in enumerate(angles):
            c = chip[i]*(1+distance/depth)
            row.append((x+radius*scale*cos(a), y-distance+c,
                        z+radius*scale*sin(a)*.94, k*r(.76, 1.08)))
        rows.append(row)
    yard.loft(rows, CLAY, cyclic=True)


def bolster(yard, q, h, lip):
    # Inset stem and a splayed load path to the heavier sole. Spent mortar
    # survives on the sheltered end, not on the projecting face.
    r = yard.r
    rows = []
    for z, w, front, shade in ((-3.37, .413, 3.91, .39), (-3.04, .428, 3.92, .62),
                               (-2.96, .399, 3.94, .95), (-2.86, .294, 4.12, .74),
                               (h-.514, .289, 4.18, .79), (h-.392, .356, 4.12, .86),
                               (h-.253, .412, 4.023, .98), (h-.19, .431, 4.02, .54)):
        row = []
        for u, v in ((-.62, 0), (.04, .021), (.63, 0), (.92, .09), (1, .24), (1, .88),
                     (.72, 1), (-.8, 1), (-1, .83), (-.99, .25), (-.9, .08)):
            row.append((q+.475+u*w+r(-.011, .011), front+v*(4.98-front)+r(-.01, .01),
                        z+r(-.021, .021), shade*r(.71, 1.08)))
        rows.append(row)
    yard.loft(rows, STONE)
    # Crosswise hollow cradles the socket. Two runs of clay have been set
    # individually, with their returns packed under the belly of the pipe.
    for sign in (-1, 1):
        rows = []
        for y, dz, k in ((3.922, .002, .84), (3.944, .013, 1.14), (lip-.013, .035, .92),
                         (lip+.087, .054, .62), (4.38, .076, .46)):
            top, bottom = [], []
            for i in range(7):
                f = i/6
                x = q+.475+sign*(.004+.265*f)
                z = h+dz+.114*f*f
                top.append((x, y, z, k*r(.87, 1.06)))
                bottom.append((x, y, h-.051, k*.65))
            rows.append(top+bottom[::-1])
        yard.loft(rows, tint(CLAY, .9), sign<0, strip=True)


def outfalls(yard):
    r = yard.r
    # Inset beds close the street side of the blind work passages. The narrow
    # sill stays one double riser higher even where the wide stair has settled.
    yard.fill(22, 60, 7.48, 8.52, -3.58, 5.86)
    yard.fill(22, 60, 4.93, 7.59, -.43, 5.83)
    yard.fill(22, 60, 4.97, 7.56, -3.5, -2.77)
    for i, d in enumerate((26.8, 37., 46., 56.2)):
        a, b = 22+9.6*i, min(31.6+9.6*i, 60)
        e, f, g = d+1.32, d+1.7, d+2.72
        for x, X in ((a, d), (e, f), (g, b)):
            yard.fill(x, X, 5.08, 7.54, -2.88, -.38)
            for z, Z in ((-2.85, -2.13), (-2.15, -.99), (-1.02, -.49)):
                for l, h in widths(x, X, 1.7, r):
                    yard.stone(l, h, 4.8, 5.64, z, Z, STONE, .07, rich=True)
        for x, X in widths(a, b, 2.45, r):
            yard.stone(x, X, 4.8, 7.61, -3.38, -2.72, STONE, .056)
        for x, X in widths(a, b, 2.04, r):
            yard.stone(x, X, 4.79, 6.37, -.542, .28, STONE, .082, rich=True)
        yard.stone(f, g, 4.46, 7.54, -2.81, -2.4, HONE, .048, rich=True)
        for j in range(3):
            yard.stone(d-.058, e+.024, 3.15+.55*j, 4.93, -3.34-.022*j,
                       -3.04+.16*j, HONE, .042, rich=True)
        # A lintel bed with three uneven load spreaders and a return at the jamb.
        yard.stone(d-.43, min(59.99, g+.56), 4.35, 5.35, -.56, -.21, STONE, .079, rich=True)
        for x in (d-.32, e+.05, g+.025):
            yard.stone(x, x+.265, 4.52, 4.99, -.98, -.49, STONE, .048)
        for j in range(5):
            x = d-.36+j*.577
            if (j+i) % 4:
                yard.stone(x, x+.563, 4.316, 4.49, -.518, -.33, tint(CLAY, .75), .023)
        for x, X, h in ((d, e, -2.72), (f, g, -2.4)):
            # Unequal dark turns, not twin flat black rectangles.
            for j in range(4):
                yard.shard(r(x+.2, X-.1), 7.4, h+.68, .47, r(.32, .75), 1.47, BED, .11, -.22)
            yard.stone(x, X, 6.86, 7.57, h-.12, h+.28, BASALT, .073)
        for j in range(2):
            q = a+.78+j*1.12
            h = -1.98+.32*j
            bolster(yard, q, h, 4.107+j*.093)
            yard.stone(q, q+.95, 3.96, 5.14, h-.216, h, HONE, .035, rich=True)
            for u in (q, q+.77):
                yard.stone(u, u+.18, 4.02, 4.96, h-.03, h+.6, STONE, .043)
            yard.stone(q-.026, q+.977, 3.97, 5.23, h+.54, h+.76, STONE, .055, rich=True)
            yard.stone(q+.15, q+.84, 4.51, 4.96, h-.04, h+.61, BED, .032)
            socket(yard, q+.472, 4.107+j*.093, h+.244, .239, .52, i==1 or i+j==3)
            for k in range(3):
                u = q+.031+.296*k
                if not (i==1 and k==0 and not j):
                    yard.stone(u, u+.287, 3.923, 4.018, h-.177, h-.011, CLAY, .019)
            for k in range(10):
                yard.shard(q+r(.141, .219) if k%2 else q+r(.742, .827), r(3.973, 4.12), h-.009,
                           r(.019, .05), .034, .043, SILT, r(-1, 1), count=5)


def joint(yard, x, y, base, top, rx, ry, strike, tilt, mat=BASALT):
    """One cooling joint with a sheared foot, chipped skirt and offset flake."""
    r = yard.r
    rows = []
    n = round(r(4.76, 7.24))
    section = []
    for i in range(n):
        theta = 2*pi*(i+r(-.12, .12))/n
        a, b = rx*cos(theta)*r(.83, 1.07), ry*sin(theta)*r(.87, 1.1)
        section.append((a*cos(strike)-b*sin(strike), b*cos(strike)+a*sin(strike),
                        r(-.05, .07), r(.62, 1.17)))
    ring = []
    for i, (a, b, q, k) in enumerate(section):
        c, d, p, m = section[i-1]
        for f in (r(.035, .14), r(.83, .964)):
            ring.append((c+f*(a-c), d+f*(b-d), p+f*(q-p), m+f*(k-m)))
    tone = tint(mat, r(.67, 1.24))
    drop = min((top-base)*.24, max(rx, ry)*.37)
    for level, scale, shade in ((0, .74, .82), (.071, .97, .99), (.22, 1., 1.),
                                (.64, .988, .93), (.93, .97, .92), (1., .86, 1.04)):
        row = []
        for u, v, f, k in ring:
            shear = level-.55
            z = base+(top-base)*level+drop*(f+(.35*v/ry-.19*u/rx)*(1-level))
            size = scale+r(-.019, .019)+f*shear
            row.append((x+u*size+shear*tilt, y+v*size+.21*shear*tilt, z,
                        shade*k*r(.8, 1.13)))
        rows.append(row)
    yard.loft(rows, tone)


def rock(yard):
    r = yard.r
    # An unbroken spandrel behind weathered pressure-release sheets. The fault
    # spacing and dip ignore the spacing of the settling pens below.
    yard.fill(22, 60.34, -5.04, 5.07, 5.6, 6.66)
    # Large wedges form the roof between oblique lines of steeper cooling joints.
    x = 22
    while x < 59.9:
        span = r(3.43, 6.36)
        X = min(60.19, x+span)
        width = X-x
        drop = r(0, 1.19)+.3*cos(x)
        for y, Y in widths(-5.43, 5.45, r(2.56, 4.98), r):
            depth = 1.09+abs(y+Y)*.18+drop
            yard.shard((x+X)*.5, (y+Y)*.5, 5.69, min(width*.73, ((x+X)*.5-22)*.85),
                       (Y-y)*.77, min(1.46, depth), BASALT, 0, -.16, 10)
        x = X
    for mid, relief, dip in ((25.83, .91, .21), (33.4, 1.31, .48),
                             (40.57, .51, .33), (44.24, 1.41, -.16), (54.18, 1.18, .45)):
        for layer in (-1, 0, 1):
            for a, b in widths(-5.04, 5.09, r(.71, 1.18), r):
                y = .5*(a+b)
                x = mid+dip*y+.82*layer+r(-.18, .18)
                lip = 4.78-relief*(1-.38*abs(layer))-.05*y*y+r(-.39, .46)
                joint(yard, x, y, lip, 6.15, r(.46, .74), (b-a)*.84, .21, -.47)
    for s in (-1, 1):
        for x, X in widths(22.17, 59.63, 1.92, r):
            centre = (x+X)*.5
            for i in range(3):
                h = r(1.01, 1.62)+i*1.67
                width = min((X-x)*r(.64, 1.05), (centre-22)*.83)
                yard.shard(centre, s*r(4.63, 5.13), h, width, r(.52, 1.04)+i*.43,
                           min(h+(.49 if s==1 else -.49), r(1.03, 1.85)),
                           BASALT, 0, -.21, 9)
        # The shoulder is mostly left in the natural rock. The stepped lower
        # extremities die into the lintel beds rather than hanging as decoration.
        for x, X in widths(22.6, 59.72, .79, r):
            centre = (x+X)*.5
            phase = sin(.71*centre+s*.56)+.6*sin(.27*centre)
            if phase<-.88:
                continue
            toe = (.82 if s<0 else .024)+r(.02, .87)
            joint(yard, centre, s*(4.44-.23*phase), toe, 5.84, (X-x)*.67,
                  r(.38, .68), r(-.12, .49), -.47)
            if phase>.25:
                joint(yard, centre+.15, s*(4.03-.19*phase), toe+r(.12, 1.32), 5.96,
                      (X-x)*.39, r(.19, .37), .39, -.54)
        # Footslope talus, intermittently exposed between the inlets.
        for i in range(45):
            x = r(22.67, 59.33)
            if s==1 and any(d-.34<x<d+3.1 for d in (26.8, 37, 46, 56.2)):
                continue
            yard.shard(x, s*r(4.41, 4.85), -3.16, r(.17, .56), r(.18, .51),
                       r(.12, .5), BASALT, .24, -.12)

    # Oblique parent sheets run *through* several rows of joints. The lower
    # edge rolls down one wall at a time; it does not trace a symmetrical vault.
    for centre, length, side, height, slope in ((27.89, 5.2, -1, 3.04, -.23),
                                                (35.32, 4.65, 1, 3.6, .18),
                                                (45.67, 6.71, -1, 3.27, -.16),
                                                (51.43, 4.08, 1, 3.04, .08),
                                                (56.18, 3.94, -1, 3.71, -.22)):
        rows = []
        for f, dz in ((-.5, 1.16), (-.46, .52), (-.29, .13), (.06, 0),
                      (.17, -.12), (.21, .22), (.44, .44), (.5, .82)):
            top, bottom = [], []
            for i, (y, fall) in enumerate(((-3.17, 1.36), (-1.78, .54), (-1.41, .11),
                                         (.41, -.07), (1.84, -.32), (2.43, -.73),
                                         (2.58, -.64), (3.53, -1.02), (4.38, -1.94), (5.2, -2.04))):
                x = centre+length*f+y*slope+r(-.06, .06)
                z = height+fall+dz+r(-.11, .13)
                bottom.append((x, side*y, z, r(.62, 1.17) if i!=6 else .49))
                top.append((x, side*y, 6.67, .6))
            rows.append(bottom+top[::-1])
        yard.loft(rows, tint(BASALT, r(.7, 1.08)), side<0, strip=True)
    # Remnants left where the excavation catches harder clusters. These pinch
    # one end of a gallery and partially bury the lowest courses on the street.
    for x, side, height in ((24.38, -1, 2.8), (31.46, 1, 1.61), (38.97, -1, 4.62),
                            (44.82, 1, 1.89), (52.19, -1, 3.71), (54.79, 1, 1.72)):
        for j in range(7):
            u = (j-3)*.204
            joint(yard, x+u, side*r(4.29, 4.81), -3.34,
                  -3.17+height*r(.68, 1.43)*(1-.61*abs(u)),
                  r(.158, .32), r(.245, .49), -.12, .29)
        for j in range(55):
            u = r(-.85, .85)
            scale = r(.065, .31)*(1-.5*abs(u))
            yard.shard(x+u, side*r(3.43, 4.61), -3.193, scale*1.12, scale*.69,
                       r(.77, 1.48)*scale, BASALT, r(-.16, .43), -.22)


def wall_course(yard, x, X, s, h, near):
    """The scour is a shallow cut through the stone, not an applied stripe."""
    r = yard.r
    rows = []
    # The outer bank has its arris towards increasing |Y|; the cheek seat faces in.
    start, sign = (1.80, 1) if near else (2.76, -1)
    crown = h-.296 if near else h
    low = -3.32
    samples = [x, x+.043, X-.043, X]
    for p in BREAKS:
        for b in (-.98, -.61, .98, 1.25, 1.85, 2.08, 3.63, 3.93):
            if x+.11 < p+b < X-.11:
                samples.append(p+b)
    for a in sorted(samples):
        edge = min(a-x, X-a)<.012
        shade = .67 if edge else r(.9, 1.04)
        back = .021 if edge else .0
        wash = 0
        for p in BREAKS:
            u = a-p
            if -.98 < u < 3.93 and not 1.25 <= u <= 1.85:
                wash = min(1., (u+.98)*3.1, (3.93-u)*3.1, abs(u-1.55)*1.66)
        # Measured out from the aisle on either side of the central wash.
        z = -2.32-.14*(start-1.6)+.015*sin(8*a)+r(-.013, .013)
        lip = crown-r(.005, .017)
        # Align the inside and outside heights so even the narrow last cap
        # triangulates like a strip; each cut retains solid wall behind it.
        face = [(.034, low, .44), (.013, z-.227, .67), (.006, z-.122, .69-.29*wash),
                (.015, z-.087, .86-.18*wash), (.015+.024*wash, z-.057, .95+.48*wash),
                (.009+.022*wash, z+.035, 1+.47*wash), (.012, z+.075, .96+.24*wash),
                (.005, z+.106, 1), (.009, min(lip-.036, max(z+.113, lip-.051)), .94), (.019, max(z+.122, lip-.022), 1.02),
                (.057, lip, 1.16)]
        row = []
        for inside in (False, True):
            for i, (depth, level, k) in enumerate(face):
                if inside:
                    depth = .24-(.052 if i==10 else .014 if i==9 else .001)
                    k = .74 if i<9 else 1.03
                depth += r(0, .009)+back*(1 if not inside else -1)
                row.append((a, s*(start+sign*depth), level, k*shade*r(.90, 1.11)))
        rows.append(row[:len(face)]+row[len(face):][::-1])
    yard.loft(rows, tint(STONE, r(.81, 1.07)), s*sign>0, strip=True)


def saddle(yard, x, X, s, h):
    r = yard.r
    rows = []
    for a, inset, shade in ((x, .024, .58), (x+.041, 0, .98), (X-.049, .003, 1.), (X, .023, .6)):
        surface, sole = [], []
        for y in (-.292, -.232, -.195, -.13, 0, .13, .195, .232, .292):
            z = h-.36+.089*(y/.29)**2-inset+r(-.004, .004)
            surface.append((a, s*(2.28+y), z, shade*r(.88, 1.05)*(.68+.37*abs(y)/.29)))
            sole.append((a, s*(2.28+y), -3.363, .4))
        rows.append(surface+sole[::-1])
    yard.loft(rows, tint(STONE, r(.88, 1.16)), s>0, strip=True)


def cheek(yard, x, s, h, replacement, broken):
    # The shoulder is set behind the slip. Only the exposed worn lip hooks
    # forward; a light replacement stands off another 25 mm in its fresh joint.
    r = yard.r
    seat = 1.791-(.025 if replacement else 0)+r(-.002, .002)
    rows = []
    length = .592
    damage = r(.17, .42)
    arris = (0, .009, damage-.061, damage, damage+.043, length-.011, length)
    if replacement:
        arris = (0, .009, .063, .121, .18, .24, .33, .408, .453, .51, .568, .581, length)
    for a in arris:
        end = a==0 or a==length
        inset = .006 if end else 0
        chip = r(.0, .0015 if replacement else .008)
        if broken and abs(a-damage)<.065:
            # Loss propagates sideways along the folded edge before it runs
            # down the body; occasionally a whole corner spalls off.
            mode = int(11*x) % 4
            if mode==0:
                chip += r(.058, .121) if a<=damage else r(.006, .017)
            elif mode==1:
                chip += r(.084, .14) if a>=damage else r(.026, .038)
            else:
                chip += r(.035, .064) if a==damage else r(.006, .029)
        if broken and int(11*x)%4==0 and a<damage-.062:
            chip += .084*(1-a)
        top = h-chip-r(.0, .002)
        base = h-.292+r(-.002, .002)
        if replacement:
            top = h-.0015+.0009*cos(9*a)
        shape = [(.009, base, .48), (.001, base+.012, .65), (.002, base+.035, .79),
                 (.005, top-.068, .91), (0, top-.034, 1.03), (-.004, top-.015, 1.12),
                 (.001, top-.005, 1.22), (.011, top, 1.34)]
        # A shallow thumb sweep on the unbroken lip leaves the body untouched.
        if replacement:
            sweep = sin(a*pi/length)**2
            shape[3:] = [(.003, top-.068, .91), (.001, top-.046, .98),
                         (.001+.003*sweep, top-.033, 1.04),
                         (.0004+.0038*sweep, top-.028, 1.12),
                         (-.001, top-.023, 1.16), (-.004, top-.015, 1.07),
                         (.001, top-.005-.003*sweep, 1.23), (.011, top-.003*sweep, 1.26)]
        row = []
        for i, (offset, z, k) in enumerate(shape):
            row.append((x+a, s*(seat+offset+inset+r(-.001, .001)*(.27 if replacement else 1)), z,
                        k*(.69 if end else r(.92, 1.06))))
        for i, (_, z, k) in reversed(list(enumerate(shape))):
            row.append((x+a, s*(seat+.038-inset*.55), z, k*.64))
        rows.append(row)
    yard.loft(rows, SLIP if replacement else tint(CLAY, r(.63, 1.03)), s>0, strip=True)


def races(yard):
    r = yard.r
    for s, h in ((-1, -1.86), (1, -1.54)):
        for a, b in ((24, 31.2), (32.4 if s<0 else 37.8, 40.8), (42, 50.4), (51.6, 55.2)):
            for near in (True, False):
                for x, X in widths(a, b, r(1.48, 1.96), r):
                    wall_course(yard, x+.004, X-.004, s, h, near)
            # A dark continuous key closes the open transverse joints. Keep the
            # mortar below the wear bed and return it just shy of the broken end.
            y, Y = sorted((s*2.013, s*2.547))
            yard.fill(a+.121, b-.046, y, Y, -3.404, h-.391)
            for x, X in widths(a, b, 1.1, r):
                saddle(yard, x+(.146 if x==a else .004), X-(.028 if X==b else .004), s, h)
            for j in range(round((b-a)/.6)):
                x = a+j*.6
                # The rebate is deliberately deeper than the fragile fired cheek.
                renewed = (s, round(x, 2)) in ((-1, 33.), (1, 42.6), (-1, 52.2))
                broken = not renewed and (r(0, 1)<.21 or (x==37.8 and s>0))
                bare = (s, round(x, 2)) in ((1, 30.6), (-1, 27.6), (-1, 45.6), (1, 38.4), (1, 53.4))
                seat = 1.819-(.025 if renewed else 0)
                # Raised shoulder below the hand and remnant of bedding mortar.
                yard.stone(x+.003, x+.597, s*seat, s*2.045, h-.349, h-r(.004, .024),
                           tint(STONE, .72 if bare else .98), .024)
                if not bare:
                    cheek(yard, x+.004, s, h, renewed, broken)
                if bare or broken:
                    for k in range(6):
                        yard.shard(r(x+.085, x+.51), s*r(1.817, 1.872), h-.014,
                                   r(.015, .062), .041, r(.036, .053), SILT, r(-1, 1), count=5)
            # Uneven sediment trapped against the sheltered edge of the foot.
            for j in range(ceil((b-a)*2.1)):
                x = r(a+.2, b-.2)
                yard.shard(x, s*r(2.69, 2.93), -3.193, r(.17, .54), r(.12, .29),
                           r(.055, .185), tint(SILT, .62), .1, -.043)
    collapse(yard)
    spouts(yard)
    accretions(yard)


def accretions(yard):
    # Concretions form in the shadow of the joint. Cluster short knuckles
    # around a larger flake and break off before the new cheek.
    r = yard.r
    for s, h in ((-1, -1.86), (1, -1.54)):
        for a, b in ((24, 31.2), (32.4 if s<0 else 37.8, 40.8), (42, 50.4), (51.6, 55.2)):
            for i in range(round((b-a)*.98)):
                x = r(a+.21, b-.27)
                if any(1.03 < x-d < 2.03 for d in BREAKS):
                    continue
                for j in range(9):
                    u = j/9
                    size = r(.019, .042)*(1.08-.54*u)
                    yard.shard(x+u*.175, s*1.812, h-.271+r(-.009, .011)+.027*u,
                               size*1.36, .053-u*.016, size, tint(SILT, r(.62, .94)),
                               .16, -.26, 6)
            # Lee side sink: small round pebbles in a dark drift by the old step.
            for x in (a+.28, b-.24):
                for j in range(21):
                    v = r(.032, .104)
                    yard.shard(x+r(-.3, .51), s*r(1.692, 1.829), -3.219,
                               v, v*.59, .056+v*.48, STONE if j%4 else SILT,
                               r(-1, 1), -.11, 6)


def spouts(yard):
    # Fit a short, replaceable U-piece over the exposed downstream saddle.
    # Its nose turns down over the transverse scour. Across the missing span
    # the last piece has lost a large shard from the far ear.
    r = yard.r
    for s, h in ((-1, -1.86), (1, -1.54)):
        for a in (24., 32.4 if s<0 else 37.8, 42., 51.6):
            broken = a==37.8
            yard.stone(a+.01, a+.27, s*1.98, s*2.58, -3.34, h-.389, STONE, .037)
            rows = []
            for x, offset, k in ((-.126, -.104, .79), (-.114, -.082, 1.33),
                                 (-.087, -.046, 1.13), (-.044, -.018, 1.04),
                                 (.042, -.007, .76), (.147, .0, .71), (.164, -.004, .54)):
                top, bottom = [], []
                for i in range(19):
                    angle = (i-9)*.157
                    u, v = sin(angle), 1-cos(angle)
                    loss = (.12 if i==16 else .063 if i>=15 else 0) if broken else 0
                    station = a+x+(loss*1.25+.44 if broken else 0)*(.164-x)
                    z = h-.354+.107*v+offset+r(-.002, .002)
                    top.append((station, s*(2.28+.233*u), z, k*r(.77, 1.11)))
                    bottom.append((station, s*(2.28+.233*u), z-.039-.006*cos(angle), k*.64))
                rows.append(top+bottom[::-1])
            yard.loft(rows, tint(CLAY, .79), s>0, strip=True)
            # Scalloped fan of washed sediment radiates from each impact point.
            for i in range(29):
                x = a-r(.14, .94)
                y = s*(2.28+r(-.43, .43)*(a-x))
                z = -2.732 if broken else -3.21
                yard.shard(x, y, z, r(.048, .248), r(.029, .089), r(.036, .081),
                           tint(SILT, .68), r(-.31, .31), .037, 5)


def collapse(yard):
    r = yard.r
    # A broken stringer has rotated into its own bed. Detached fired shells
    # accumulate along the outside edge, never in the swim path.
    yard.stone(31.2, 37.8, 1.8, 2.76, -3.38, -2.72, tint(SILT, .64), .088, rich=True)
    for j in range(23):
        x = r(31.38, 37.58)
        yard.shard(x, r(2.09, 2.59), -2.735, r(.22, .62), r(.17, .36),
                   r(.055, .126), SILT, -.11, -.025)
    for x, y, w, d, h, yaw, slope in ((31.92, 2.43, 1.29, .41, .086, .19, -.044),
                                      (33.4, 2.56, 1.31, .49, .19, -.28, .09),
                                      (35.18, 2.29, .79, .53, .24, -.25, -.13),
                                      (36.99, 2.42, 1.25, .48, .103, .24, .031)):
        yard.stone(x-w/2, x+w/2, y-d/2, y+d/2, -3.07, -2.72+h,
                   STONE, .067, angle=yaw, lean=slope, rich=True)
    for j in range(79):
        x, y = r(31.36, 37.58), r(2.03, 2.85)
        height = .51 if x<32.8 or x>35.67 else 1
        yard.shard(x, y, -2.741 if y<2.66 else -3.21, r(.052, .19), r(.041, .125),
                   height*r(.079, .23), STONE if j%3 else BASALT, r(-1, 1), .15)
    for j in range(29):
        x, y = r(31.43, 37.56), r(1.95, 2.61)
        angle = r(-1.6, 1.6)
        rows = []
        for z in (-2.759, -2.719):
            row = []
            for u, v in ((-.14, -.037), (.092, -.091), (.133, -.006), (.097, .082), (-.087, .074)):
                row.append((x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle),
                            z+u*.36+v*.49, r(.69, 1.26)))
            rows.append(row)
        yard.loft(rows, CLAY)

    fallen_lining(yard, 31.32, 32.63, -.042, -.08)
    fallen_lining(yard, 35.76, 37.72, .016, .106)


def fallen_lining(yard, start, end, pitch, drift):
    # Two pieces of a broken moulded bed have settled at different angles.
    # The same fracture cuts across the fired skin and the bearing below it.
    r = yard.r
    seam = [r(-.091, .048)+.061*sin(i*.27) for i in range(23)]
    for j in (0, 1):
        for clay in (False, True):
            rows = []
            for f, k in ((0, .74), (.034, .98), (.39, 1), (.81, .92), (.974, 1.1), (1, .73)):
                face, underside = [], []
                for i in range(23):
                    angle = (i-11)*.137
                    mid = (start+end)*.5+seam[i]
                    x0, x1 = ((start+.071*cos(i*.74), mid-.037) if not j else
                              (mid+.038, end-.063*sin(i*.84)))
                    a = x0+(x1-x0)*f
                    y = 2.29+(.241 if clay else .329)*sin(angle)+drift*(a-(start+end)*.5)
                    line = -2.523+pitch*(a-start)+.14*(y-2.29)+.033*j
                    z = line+(.247 if clay else .265)*(1-cos(angle))+r(-.006, .006)
                    if clay:
                        if j==0 and i<6:
                            z -= (.061+.042*sin(f*6+1))*(1-i/6)
                        lower = z-.039
                    else:
                        z -= .027 if i>=6 or j else .095*(1-i/6)+.027
                        lower = -2.889+.14*(y-2.29)
                    face.append((a, y, z, k*r(.83, 1.12)*(.76+.26*abs(sin(angle)))))
                    underside.append((a, y, lower, .61*k))
                rows.append(face+underside[::-1])
            yard.loft(rows, CLAY if clay else STONE, True, strip=True)


def light_trap(yard):
    r = yard.r
    # The low soffit runs through both slots and the offset pocket. Behind it
    # solid backing steps up to the two different heights of the neighbouring roofs.
    yard.fill(60, 69.55, -5.15, 5.15, -.31, 6.14)
    yard.fill(69, 71.82, -9, 9, -.4, 7.8)
    yard.fill(59.99, 60.38, -8.97, -4.89, -.38, 6.04)
    yard.fill(59.99, 60.38, 4.89, 8.17, -.38, 6.04)
    for x, X in widths(60, 72, 1.64, r):
        for y, Y in widths(-4.99, 5, r(2.32, 3.78), r):
            yard.stone(x, min(X, 71.58), y, Y, -.386, .18, tint(STONE, .72), .034, rich=True)
    for x, X, left, right, half in ((60, 62, 1.2, 4.2, 5.04), (69, 72, -3.6, -.6, 9)):
        for y, Y in ((-half, left), (right, half)):
            yard.fill(x+.1, X-.146, y, Y, -3.55, -.4 if X==72 else -.29)
            for z, Z in ((-3.39, -2.63), (-2.66, -1.84), (-1.88, -.86), (-.89, -.33)):
                for a, b in widths(y, Y, 1.88, r):
                    end = 71.88 if X==72 and Z>-.4 else X
                    yard.stone(x, end, a, b, z, Z, STONE, .065, rich=True)
        # A long bearing over the hole; no leaf or moving mechanism here.
        for j in (x, X-.68):
            yard.stone(j, j+.68, left-.43, right+.43, -.398, .37, HONE, .051, rich=True)
    for y, Y in ((-5.49, -4.8), (4.8, 5.49)):
        yard.fill(60, 69.25, y, Y, -3.58, -.21)
        for z, Z in ((-3.41, -2.29), (-2.32, -1.44), (-1.49, -.34)):
            for x, X in widths(62, 69, 1.62, r):
                yard.stone(x, X, y-.11, Y+.11, z, Z, BASALT, .087, rich=True)
    # The pocket breaks down toward the two blind corners opposite the slots.
    for x, y, direction in ((62.14, -4.63, 1), (68.86, 4.63, -1)):
        for i in range(25):
            yard.shard(x+direction*r(.04, 1.51), y+direction*r(.06, 1.93), -3.17,
                       r(.18, .77), r(.18, .79), r(.08, .73), BASALT, -.27, -.16)
        for i in range(14):
            joint(yard, x+direction*r(.08, .53), y+direction*(.25+i*.224), -3.32,
                  r(-2.43, .04), r(.29, .61), r(.19, .38), .42, -.14)
    # Offset parings around the two heavily rubbed returns. The shallow lower
    # rebate steps away where the high service head meets the narrow jamb.
    for x, left, right in ((59.87, 1.2, 4.2), (68.86, -3.6, -.6)):
        for y, outward in ((left, -1), (right, 1)):
            for z, Z, width, reach in ((-3.32, -2.69, .56, .26), (-2.72, -2.47, .47, .21),
                                       (-2.51, -.91, .36, .14), (-.94, -.38, .46, .22)):
                yard.stone(x-reach, x+.43, y, y+outward*width, z, Z,
                           HONE if z==-2.51 else STONE, .044, rich=True)
        yard.stone(x-.18, x+.5, left-.46, right+.46, -.395, .08, HONE, .049, rich=True)
    # Broad exposed risers: cut lower headers, then broken natural backing at height.
    for x, X, y, Y, top in ((59.53, 60.36, -4.97, 4.97, 5.89), (71.31, 72, -9, 9, 7.8)):
        z = -.358
        while z<top-.01:
            Z = min(top, z+r(.82, 1.65))
            if top-Z<.4:
                Z = top
            for u, v in widths(y, Y, r(1.94, 3.82), r):
                # Recess this course behind the bearing. The underside and both
                # returns land in the jambs; only the rubbed lintel comes forward.
                end = 71.87 if X==72 and z<0 else X
                yard.stone(x, end, u, v, z, Z, STONE if z<.3 else BASALT, .109, rich=True)
            z = Z-.035 if Z<top else Z
    # Finish the back at the common plane without a false rim at the opening.
    back = max(x for x, y, z in yard.points)
    yard.points = [(x+max(0., x-71.91)*(72.-back)/(back-71.91), y, z)
                   for x, y, z in yard.points]
    for i in range(26):
        yard.shard(r(59.68, 60.07), r(-4.84, 4.84), r(1.29, 5.07),
                   r(.28, 1.21), r(.52, 1.43), r(.67, 1.52), BASALT, .3, -.24)


def build(lib):
    street = Yard(1773)
    floor(street)
    gallery(street)
    street.finish(lib, 'SM_Flume')
    for seed, name, sculpt in ((581, 'SM_Runs', races), (237, 'SM_Outfalls', outfalls),
                               (771, 'SM_SleeveRock', rock), (320, 'SM_LightTrap', light_trap)):
        yard = Yard(seed)
        sculpt(yard)
        yard.finish(lib, name)


if __name__ == '__main__':
    import sys
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
