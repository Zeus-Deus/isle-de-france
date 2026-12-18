"""A storm-torn fig and the sun-rotted end of a survey sling. Metres, Z up.
Plant at the soil line. Local +Y faces the tread; the high spur turns toward -X.
"""
from pathlib import Path
import json
import sys
import numpy as np
from scipy.interpolate import CubicSpline
from assets import Assets, mesh


TAU = np.pi * 2
UP = np.array([0., 0., 1.])


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def sat(a):
    return np.clip(a, 0., 1.)


def spline(axis, count):
    a = np.array(axis, float)
    t = np.r_[0., np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1).cumsum()]
    path = CubicSpline(t, a, bc_type='natural')
    s = np.linspace(0, t[-1], count)
    tangent = unit(path(s, 1)[:, :3])
    start = np.eye(3)[np.argmin(np.abs(tangent[0]))]
    side = []
    for normal in tangent:
        start = unit(start - normal * (start @ normal))
        side.append(start)
    return path(s), tangent, np.array(side), np.cross(tangent, side), s


class Surface:
    """Closed section lofts; normals include both sides of each section seam."""
    def __init__(self):
        self.parts = []
        self.n = 0

    def loft(self, p, color, uv=None, finish=None, strip=False):
        rows, cols = p.shape[:2]
        # Around the section first, then up the stem.
        i = np.arange((rows-1)*cols).reshape(-1, cols)
        j = np.roll(i, -1, axis=1)
        faces = np.stack((i, j, j+cols, i, j+cols, i+cols), axis=-1).reshape(-1, 3)
        a = i[0]
        b = j[0]
        k = rows*cols
        if strip:
            # A fan would cut across the concave torn edges. Zip front to
            # back along corresponding warp threads instead.
            a = (np.arange(cols//2+1)-cols//4) % cols
            b = (cols//2-a) % cols
            rim = np.vstack((np.c_[a[:-1], a[1:], b[1:]], np.c_[a[:-1], b[1:], b[:-1]]))
            rim = rim[(rim[:, 0]!=rim[:, 1]) & (rim[:, 1]!=rim[:, 2]) & (rim[:, 0]!=rim[:, 2])]
            assert cols%4 == 0
            faces = np.vstack((faces, rim[:, ::-1], rim+k-cols))
        else:
            faces = np.vstack((faces, np.c_[b, a, np.full(cols, k)],
                               np.c_[a+k-cols, b+k-cols, np.full(cols, k+1)]))

        def closed(data):
            v = np.broadcast_to(data, (rows, cols, np.shape(data)[-1]))
            if strip:
                return v.reshape(k, -1)
            return np.vstack((v.reshape(k, -1), v[[0, -1]].mean(axis=1)))

        points = closed(p)

        payload = [points, faces+self.n, closed(color)]
        if uv is not None:
            payload.extend([closed(uv), closed(finish)])
        self.parts.append(payload)
        self.n += len(points)

    def save(self, lib, name, timber=True):
        p, t, c, *aux = [np.vstack(x) for x in zip(*self.parts)]
        # Relax only severe pinches in the fracture lip and folded tips.
        for _ in range(12):
            a, b, d = p[t].transpose(1, 0, 2)
            f = mesh.unit(np.cross(b-a, d-a))
            n = mesh.unit(mesh.accum(len(p), t, f))
            pinch = np.sum(f*n[t].mean(axis=1), axis=1) < .024
            if not pinch.any():
                break
            idx = np.unique(t[pinch])
            weights = np.bincount(t.ravel())[idx, None]
            local = mesh.accum(len(p), t, (a+b+d)/3)[idx]/weights
            p[idx] += .45*(local-p[idx])
        else:
            raise ValueError('Fold in section loft')
        if timber:
            w = n**4
            w /= w.sum(1, keepdims=True)
            lib.add(name, 'M_CopseWood', p, t, uv=p[:, [0, 2]], uv1=np.c_[p[:, 1], w[:, 0]],
                    c=np.c_[c, w[:, 2]], n=n)
        else:
            lib.add(name, 'M_SurveyMetal', p, t, uv=aux[0], uv1=aux[1], c=c, n=n)


# The long compression side is bent back across the split. The short,
# ragged side still carries most of its bark. A cavity follows the pith.
BOLE = [(0., 0., -.32, .304), (.016, -.025, .02, .292),
        (.074, -.077, .38, .231), (.084, -.157, .76, .209),
        (.027, -.159, 1.08, .227), (-.028, -.087, 1.32, .202),
        (-.064, -.048, 1.61, .184), (-.138, .031, 1.92, .196),
        (-.233, .157, 2.13, .169), (-.369, .23, 2.35, .154),
        (-.426, .337, 2.59, .141), (-.451, .381, 2.76, .128)]


def stem(wood, axis, rows, cols, seed, leader=False, broken=False, root=False):
    curve, t, u, v, s = spline(axis, rows)
    center = curve[:, :3]
    r = curve[:, 3:4]
    h = s[:, None]/s[-1]
    a = TAU*np.arange(cols)/cols
    angle = a + .096*np.sin(1.9*s[:, None]+seed) + .043*np.cos(5.3*s[:, None]+seed)
    e = np.cos(angle)[:, :, None]*u[:, None]+np.sin(angle)[:, :, None]*v[:, None]
    flow = angle + .031*np.sin(5*angle+3.1*s[:, None])
    ridge = np.sin(5*flow+seed)+.61*np.cos(8*angle+seed*3+h*4)
    furrow = (.5+.5*np.cos(13*flow+seed+2*h))**4
    lobe = .053*ridge + .05*np.sin(3*angle+h*4+seed) - .055*furrow
    if leader:
        lobe += .12*ridge*np.exp(-((h-.08)/.17)**2)
        lobe += .011*np.sin(29*angle+4*h)+.012*np.cos(18*flow+6*h)
        # Swollen ridges behind the forks, with a tighter fold on the
        # underside where the secondary cambium has rolled over.
        for at, facing, extent in [(1.13, (0., -1., 0.), .23), (1.76, (1., 0., 0.), .14),
                                   (2.03, (-1., 0., 0.), .18)]:
            rise = (center[:, 2:3]-at)/extent
            width = (1-e@facing)*4.8
            lobe += .145*np.exp(-rise**2-width)-.036*np.exp(-6*(rise+.96)**2-width)
    if root:
        e[:, :, 2] *= 1.22
    p = center[:, None] + (r*(1+lobe))[:, :, None]*e
    z = p[:, :, 2]
    # Grey cortex to amber underbark to a sun-silvered splinter face.
    exposed = sat(.28 + .66*h + .19*ridge + .22*np.cos(2*flow+5*h+seed))
    if leader:
        exposed = sat((.28+.74*h+.25*np.sin(3*flow+7*h)+.08*ridge-.38*furrow)*1.47-.43)
    if root:
        exposed *= .25
    c = [.125, .092, .066]+exposed[:, :, None]*[.338, .308, .253]
    c *= ((1+.074*ridge-.38*furrow+.048*np.sin(9*angle+24*h))*(.61+.39*sat(z*1.72)))[:, :, None]
    if leader:
        streak = np.sin(21*flow+3*np.sin(2.4*h+3*flow))+np.cos(8*angle+9*h)
        c *= (1-.18*sat(streak-.35)-.24*sat(-streak-1.1))[:, :, None]
        c *= (1-.19*sat(2.6*np.cos(5*flow+2.7*h)-1.4)*np.sin(9*h)**2)[:, :, None]
    if broken:
        # Offset the torn edge along the grain; shrink into the hollow around
        # a dark core rather than plugging the fracture with a flat disc.
        radius = r[-1, 0]
        cut = (.58*np.cos(a+.44)+.26*np.sin(3*a+1.3)+.19*np.sin(9*a+seed)
               +.13*np.cos(13*a)+.11*np.sin(19*a+.83))
        if leader:
            cut += 2.22*(.5+.5*np.cos(a+.18))**14 + .79*(.5+.5*np.cos(7*a+.4))**5
            cut += .36*(.5+.5*np.sin(23*a+2.7))**5
        step = cut*radius
        factor = sat(1-(1-h)*s[-1]/(radius*3.1))**1.5
        p += (factor*step)[:, :, None]*t[-1]
        border = p[-1]-center[-1]-step[:, None]*t[-1]
        rings = [( .945, .985, .038, .49), (.88, .947, .018, .38), (.82, .91, -.048, .43),
                 (.76, .84, -.097, .33), (.68, .69, -.195, .38), (.55, .52, -.29, .26),
                 (.46, .42, -.395, .19), (.40, .35, -.6, .11), (.32, .22, -.97, .051),
                 (.26, .12, -1.32, .035), (.15, 0., -1.44, .029)]
        lip, heart = [], []
        for width, splinter, depth, value in rings:
            lip.append(center[-1]+width*border+(splinter*step+radius*depth)[:, None]*t[-1])
            split = (.5+.5*np.cos(16*a+1.8*np.sin(5*a)+width))**9
            fiber = 1.08+.18*np.sin(17*a+width*5)+.14*np.cos(4*a)-.56*split
            heart.append(value*fiber[:, None]*[1.23, .957, .625])
        p = np.concatenate((p, lip))
        c = np.concatenate((c, heart))
    wood.loft(p, c)
    return p[:rows], center, t, c[:rows]


def peel(wood, shell, row, col, count, twist, reach, width):
    """Split outer cortex lifting in long curled flakes with a dark underside."""
    p, center, tangent, colors = shell
    a = np.arange(count)
    k = row + a
    q = a/(count-1)
    col %= p.shape[1]
    up = tangent[k]
    normal = unit(p[k, col]-center[k])
    cross = unit(np.cross(up, normal))
    theta = twist*q**2*(1.9-1.11*q)
    axis = np.cos(theta[:, None])*normal+np.sin(theta[:, None])*cross
    side = np.cross(up, axis)
    spine = p[k, col]+normal*(reach*q**2-.015*(1-q)**3)[:, None]
    spine += cross*(.13*reach*np.sin(4*q))[:, None]
    # Rounded shoulders, almost planar fracture faces.
    a = TAU*np.arange(16)/16
    x = np.cos(a)
    y = np.sin(a)
    w = width*(.74+.28*np.sin(q*4)+.075*np.cos(16*q+col)-.24*q**4)
    thick = (.0042+.0013*np.sin(q*8))*(1-.46*q**5)
    leaf = spine[:, None] + ((y*w[:, None])[:, :, None]*side[:, None]
                              + (x*thick[:, None] + w[:, None]*.23*y**2)[:, :, None]*axis[:, None])
    leaf += ((np.sin(5*y+col)+y*2)*.0027*q[:, None]**3)[:, :, None]*up[:, None]
    shade = (.82+.16*np.cos(12*y+col)+.12*x+.12*np.sin(q[:, None]*7))
    tint = [.212, .123, .069]+(.5+.5*x)[:, None]*[.091, .124, .122]
    wood.loft(leaf, shade[:, :, None]*tint, strip=True)


def build_wood():
    wood = Surface()
    main = stem(wood, BOLE, 91, 96, 1.6, leader=True, broken=True)
    # Unequal buttresses follow the rise toward the path; on the low side
    # the bare lateral roots travel further before returning underground.
    for i, (x, y, z, swing, scale) in enumerate([
            (.88, .26, .04, -.11, 1.), (-.05, .72, .125, .077, .74),
            (-.81, .39, .142, .14, .9), (-1.09, -.39, -.023, -.13, .66),
            (-.35, -1.03, -.234, .15, .81), (.49, -.94, -.25, .085, .68),
            (1.07, -.46, -.216, .12, .55)]):
        axis = [(.04, -.067, .41*scale, .139*scale),
                (.24*x, .24*y, .197*scale+.24*z, .148*scale),
                (.47*x-.6*swing*y, .47*y+.6*swing*x, .046*scale+.47*z, .114*scale),
                (.73*x-swing*y, .73*y+swing*x, .73*z, .071*scale),
                (x, y, z-.184, .033*scale)]
        stem(wood, axis, 21, 17, i+3.4, root=True)
    # An elbow that retains one side of the old crown, and a hooked stump
    # where the uphill scaffold came away with it.
    elbow = stem(wood, [(.036, -.12, .86, .145), (.089, -.258, 1.159, .155),
                 (.135, -.418, 1.391, .134), (.256, -.678, 1.532, .12),
                 (.358, -.935, 1.602, .093), (.338, -1.119, 1.754, .084),
                 (.344, -1.215, 1.989, .079), (.289, -1.369, 2.113, .067),
                 (.237, -1.594, 2.191, .054), (.251, -1.756, 2.327, .039)], 52, 33, 2.3, broken=True)
    spur = stem(wood, [(-.141, .059, 1.817, .117), (-.311, .127, 2.013, .128),
                (-.506, .102, 2.128, .098), (-.793, .151, 2.19, .077),
                (-.928, .278, 2.266, .064), (-1.043, .392, 2.431, .056),
                (-1.189, .493, 2.493, .044)], 33, 27, 4.1, broken=True)
    branches = [
        [(.341, -1.103, 1.75, .059), (.198, -1.237, 1.847, .051),
         (.03, -1.411, 1.861, .036), (-.145, -1.527, 1.947, .032), (-.226, -1.64, 2.118, .025)],
        [(.232, -1.567, 2.175, .038), (.156, -1.637, 2.311, .03),
         (.14, -1.65, 2.545, .025), (.167, -1.75, 2.737, .016), (.138, -1.762, 2.871, .009)],
        [(.144, -1.652, 2.533, .021), (.064, -1.78, 2.64, .014), (-.065, -1.872, 2.661, .009)],
        [(.294, -1.34, 2.103, .041), (.429, -1.535, 2.22, .029), (.492, -1.59, 2.393, .022)],
        [(.317, -.827, 1.57, .086), (.529, -.911, 1.664, .061), (.664, -.982, 1.841, .048),
         (.838, -1.142, 1.888, .036), (.924, -1.211, 1.984, .026)],
        [(-.9, .251, 2.254, .049), (-.99, .222, 2.351, .039), (-1.038, .157, 2.482, .031)],
        [(-.423, .285, 2.49, .067), (-.49, .438, 2.596, .06), (-.542, .617, 2.633, .047),
         (-.524, .703, 2.728, .041)],
        [(-.059, -.052, 1.635, .102), (.075, -.023, 1.778, .097),
         (.223, -.011, 1.893, .068), (.327, .063, 2.054, .061)],
        [(.08, -.393, 1.293, .063), (-.042, -.506, 1.423, .051), (-.117, -.513, 1.59, .044)],
        [(-.361, .225, 2.366, .06), (-.32, .179, 2.503, .046), (-.348, .133, 2.644, .028)]]
    for i, axis in enumerate(branches):
        stem(wood, axis, len(axis)*4, 14, i+.81, broken=True)
    for params in [(14, 12, 14, -.89, .054, .033), (22, 43, 21, .94, .064, .034),
                   (33, 71, 13, -1.68, .057, .028), (42, 48, 23, -.82, .086, .039),
                   (48, 51, 15, .56, .052, .026), (54, 91, 14, 1.34, .058, .023),
                   (66, 64, 17, .81, .074, .031), (70, 60, 16, -.72, .053, .018),
                   (73, 29, 14, -1.25, .082, .039), (57, 8, 24, .52, .073, .021),
                   (13, 30, 12, .47, .049, .03), (17, 81, 24, -.77, .063, .029)]:
        peel(wood, main, *params)
    peel(wood, elbow, 16, 7, 16, .87, .044, .019)
    peel(wood, elbow, 21, 20, 13, -.74, .049, .016)
    peel(wood, spur, 7, 23, 11, -.96, .065, .018)
    return wood


def build_remnant(wood):
    kit = Surface()
    p, f, _ = wood.parts[0]
    tri = p[f]
    # Locate the actual north skin between bark ribs, not a nominal radius.
    def face(x, z):
        a, b, d = tri.transpose(1, 0, 2)
        b = b-a
        d = d-a
        det = b[:, 0]*d[:, 2]-b[:, 2]*d[:, 0]
        u = ((x-a[:, 0])*d[:, 2]-(z-a[:, 2])*d[:, 0])/det
        v = (b[:, 0]*(z-a[:, 2])-b[:, 2]*(x-a[:, 0]))/det
        hit = (u>=0)&(v>=0)&(u+v<=1)
        return (a[:, 1]+b[:, 1]*u+d[:, 1]*v)[hit].max()

    z0 = 1.58
    x0 = -.057
    # A severed loop held by two oxidised tacks, splayed into two tails.
    # Each strip has a real folded edge, back, and asymmetric torn end.
    for i, (offset, half, length, roll, sweep) in enumerate([
            (-.019, .0255, .427, -1.02, -.084), (.024, .019, .279, .64, .066)]):
        q = np.linspace(0, 1, 42)[:, None]
        angle = TAU*np.arange(40)/40
        w = 2/np.pi*np.arcsin(np.sin(angle))
        edge = .00145*np.tanh(3.9*np.cos(angle))
        x = x0+offset+sweep*q**1.31+.019*np.sin(4*q)+half*w*np.cos(q*roll)-edge*np.sin(q*roll)
        z = z0-length*q+.003*w+.008*w*q**3+(.003*np.sin(13*w+i)+.002*np.cos(8*w))*q**4
        contact = face(x0+offset, z0-.017)+.008
        y = (contact + .057*np.sin(3*q) + .019*q + half*w*np.sin(q*roll)
             +.003*np.sin(5*w+8*q)*(.25+.75*q)+edge*np.cos(q*roll))
        p = np.stack((x, y, z), axis=2)
        # Angle zero is on the outside; advance toward +X, then down -Z.
        wash = sat(.3+.23*np.sin(11*q+2*w)+.15*np.cos(24*w+7*q)+.41*q**3)
        cloth = [.553, .121, .036]+wash[:, :, None]*[.143, .208, .139]
        cloth *= (1-.18*sat((abs(w)-.72)*5)-.28*np.exp(-((q-.052)/.061)**2-7*w*w))[:, :, None]
        cloth *= (.83+110*edge+.064*np.sin(29*w+q))[:, :, None]
        shade = np.concatenate((cloth, np.full_like(cloth[:, :, :1], .797)), axis=2)
        uv = np.stack((x*2.7, z*2.4), axis=2)
        kit.loft(p, shade, uv, [0., .98], strip=True)
        for j in [3, 5, 9, 12, 14, 16]:
            # Sink each yarn into the thickness, one ring before the tear.
            start = (p[-2, j]+p[-2, 20-j])*.5
            tip = p[-1, j]
            path = [(*start, .00107), (*(tip+[.002, .001, -.006]), .00086),
                    (*(tip+[.008*np.sin(7*j), -.004, -.012-.024*abs(np.cos(j))]), .00056)]
            line, _, u, v, s = spline(path, 6)
            a = TAU*np.arange(6)/6
            strand = line[:, None, :3]+line[:, None, 3:]*(np.cos(a)[:, None]*u[:, None]+np.sin(a)[:, None]*v[:, None])
            kit.loft(strand, [.541, .28, .111, .88], strand[:, :, [0, 2]], [0., .97])
        x = x0+offset
        z = z0-.017
        a = TAU*np.arange(24)/24
        # Shoulder, rusted washer and peened crown in one continuous profile.
        seat = contact+.0076+i*.0037
        profile = [(contact-.039, .0029), (seat-.005, .0031), (seat-.001, .0034),
                   (seat, .009), (seat+.002, .0105), (seat+.004, .0094),
                   (seat+.005, .0063), (seat+.006, .0057), (seat+.008, .005), (seat+.0084, .003)]
        y, radius = np.array(profile).T[:, :, None]
        radius = radius*(1+.061*np.sin(7*a+4*i))
        pin = np.stack((x+radius*np.cos(a), y+.00037*np.cos(9*a), z-radius*np.sin(a)), axis=2)
        rust = (.61+.27*np.cos(5*a+347*y)+.12*np.sin(a-796*y))[:, :, None]
        kit.loft(pin, [.046, .032, .027, .49]+rust*[.168, .04, .008, .29],
                 pin[:, :, [0, 2]]*9, [.53, .68])
    return kit


def build(lib):
    wood = build_wood()
    wood.save(lib, 'SM_SplitFig')
    build_remnant(wood).save(lib, 'SM_SplitFigRemnant', timber=False)


def placement():
    pose = [-12442., 24111., 2239.86103, 0., 0., 0., 1., 1., 1.]
    # Keep the split and low leader solid for an inspection from behind
    # without baking the thin strands of the sling into terrain collision.
    stems = [(0., -.12, .39), (-.25, .12, .21), (.04, -.46, .28), (.32, -.81, .21)]
    roots = [[.01*pose[0]+x, .01*pose[1]+y, r] for x, y, r in stems]
    return dict(solids=[], clearing=roots, stands=[
        dict(mesh=name, folder='Windbreak', cull=8200, shadow=True, trace=True,
             collision=False, poses=[pose]) for name in ('SM_SplitFig', 'SM_SplitFigRemnant')])


if __name__ == '__main__':
    destination = Path(sys.argv[1])
    library = Assets(destination/'assets')
    build(library)
    library.commit()
    (destination/'placement.json').write_text(json.dumps(placement(), indent=2)+'\n')
