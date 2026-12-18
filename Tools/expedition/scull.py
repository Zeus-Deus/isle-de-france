"""Relaxed right hand on entry. +X palm, -Y thumb, +Z distal from wrist.
Measurements in mm until transfer. Mirror local Y for the other hand.
"""
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
from assets import Assets, block, mesh
from hardware import Kit
from hand import smooth, union, unit
import wrap


def pose():
    # Keep the grip's bone lengths. The MCP heads form an oblique arch;
    # the small finger rolls in, the index trails the middle slightly.
    rays = wrap.DIGITS.copy()
    lengths = np.linalg.norm(np.diff(rays[:, :, :3], axis=1), axis=2)
    rays[:, 0, :3] = [[1., -29., 86.], [-1., -7.2, 90.5], [1., 13.2, 86.],
                      [4.8, 31.7, 77.], [10., -19., 26.]]
    for i, stops in enumerate([
            [(2.1, -28.9), (5.8, -29.8), (12.3, -29.1)],
            [(.6, -7.5), (6.4, -7.9), (14.2, -7.5)],
            [(5.6, 13.1), (12.1, 13.3), (21.5, 12.9)],
            [(10.5, 32.2), (17.8, 33.2), (26.1, 32.8)],
            [(14.4, -37.), (17.2, -50.2), (26.6, -56.)]]):
        for j, (x, y) in enumerate(stops):
            a, b, z = rays[i, j, :3]
            dz = np.sqrt(lengths[i, j]**2-(x-a)**2-(y-b)**2)
            rays[i, j+1, :3] = x, y, z+dz
    return rays


def bell(x, width):
    return np.exp(-(x/width)**2)


def finger(x, y, z, ray, thumb):
    # Loft variable ellipses across the joints. Between them the pulp
    # stays full; most of the taper is in the lateral and dorsal planes.
    waist = [.915, .923, .944] if thumb else [.867, .874, .935]
    sections = []
    for j, (a, b) in enumerate(zip(ray, ray[1:])):
        middle = .47*a+.53*b
        middle[3] *= waist[j]
        middle[0] += .35
        sections.extend([a, middle])
    sections = np.vstack([*sections, ray[-1]])
    axis = sections[:, 2]
    h = np.clip(z, axis[0], axis[-1])
    a, b, _, radius = np.moveaxis(PchipInterpolator(axis, sections)(h).astype('f'), -1, 0)
    a += .25*(z-h)
    b += (-.23 if thumb else 0.)*(z-h)
    dx, dy = x-a, y-b
    if thumb:
        dx, dy = dx*.43+dy*.903, dy*.43-dx*.903
    dorsal = smooth(-dx/6.)
    nail = smooth((z-ray[-1, 2]+15.)/10.)*dorsal
    # Round off the corners of the pad but keep a flatter nail bed.
    depth = 1.059+.036*(1.-dorsal)-.17*nail
    side = .978-.052*smooth((z-ray[-2, 2])/15.)
    r = np.sqrt((dx/depth)**2+(dy/side)**2+(z-h)**2)
    return r-radius-.57*nail*bell(abs(dy)-.65*radius, 1.94)


def sculpt(rays):
    start = np.array([-32.7, -79.3, -34.1])
    pitch = 1.12
    axes = tuple(slice(a, b, pitch) for a, b in zip(start, [51., 58., 211.]))
    x, y, z = [a.astype('f') for a in np.ogrid[axes]]
    # Carpal section to metacarpal fan: centre, dorsal depth, width.
    # The proximal dome continues into the arm even when the wrist bends.
    chart = np.array([
        [0., -2.63, 0., 22.58, 27.45], [6., -2.86, -.2, 22.92, 28.1],
        [22., -2., .1, 19.5, 31.8], [46., -2.35, 1., 15.1, 36.3],
        [67., -.7, .8, 14.8, 40.], [80., .8, .2, 14., 40.3]])
    h = np.clip(z, 0., 80.)
    cx, cy, rx, ry = np.moveaxis(PchipInterpolator(chart[:, 0], chart[:, 1:])(h).astype('f'), -1, 0)
    arch = smooth((z-30.)/48.)
    dx = (x-cx+.132*np.minimum(z, 0.)-arch*.0034*(y+6.)**2)/rx
    dy = (y-cy)/ry
    dz = (z-h)/np.where(z<0., 24.9, 17.5).astype('f')
    r = np.sqrt(dx*dx+dy*dy+dz*dz)
    arch = arch+.59*bell(z-4., 13.)*smooth(-dx)
    skin = (r-1.-.145*arch*np.maximum(0., 1.-dx**4-dy**4-dz**4))*rx

    def pad(o, radii, blend, tilt=0.):
        nonlocal skin
        u = (x-o[0]-tilt*(z-o[2]))/radii[0]
        v, w = (y-o[1])/radii[1], (z-o[2])/radii[2]
        skin = union(skin, (np.sqrt(u*u+v*v+w*w)-1.)*min(radii), blend)

    pad((9., 23., 43.), (12.1, 15.3, 36.), 9.1, .08)
    pad((12., -18., 38.), (13.8, 18.1, 32.), 9., .11)
    pad((2., -26., 62.), (13.7, 14.5, 27.), 9.)
    # First web: a thin sloping adductor bridge, not a second thumb pad.
    pad((8.4, -36.1, 64.), (7.9, 16., 23.), 8., .033)
    pad((11.5, -40.5, 76.), (6.2, 11., 11.6), 7.6, .16)
    pad((8.9, -1., 84.), (8.5, 36.5, 14.), 8.)
    for i, ray in enumerate(rays.astype('f')):
        # Fade the soft union before the proximal joints. Raise the web
        # between the middle rays, set the little finger web lower.
        fade = smooth(((108., 111., 111., 101., 78.)[i]-z+.18*x)/18.)
        skin = union(skin, finger(x, y, z, ray, i==4), .45+10.*fade)
    for y0, height, xo in ((-18., 111., 2.), (3.15, 109., 2.7), (22.8, 100., 6.)):
        pad((xo, y0, height-15.), (6.9, 10.1, 15.), 5., .18)
    p, f, _, _ = marching_cubes(skin, 0., spacing=(pitch,)*3,
                                gradient_direction='ascent', allow_degenerate=False)
    p = start+p
    edges = np.vstack([f[:, [i, (i+1)%3]] for i in range(3)])
    adj = coo_matrix((np.ones(len(edges)), edges.T), shape=(len(p),)*2).tocsr()
    degree = adj.sum(1).A
    for k in (.58, -.32, .56, .34, .27):
        p += k*(adj@p/degree-p)
    if np.einsum('ij,ij->', p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]]))<0:
        f = f[:, [0, 2, 1]]
    return p, f


def skin_detail(p, f, rays):
    a, b, c = p[f].transpose(1, 0, 2)
    n = mesh.unit(mesh.accum(len(p), f, np.cross(b-a, c-a)))
    x, y, z = p.T
    back = smooth((-x-1.)/11.)
    palm = smooth((x-5.)/10.)
    relief = back*(1.44*bell(y-22., 8.)*bell(z-17., 11.) +
                   .58*bell(y+21., 10.)*bell(z-20., 14.))
    vein = back*bell(y+.22*z-13.+3.*np.sin(.072*z), 2.15)*bell(z-28., 36.)
    vein += .62*back*bell(y-.34*z+12.+1.2*np.sin(.18*z), 1.78)*bell(z-31., 18.)
    wrist = z-7.-.047*y+.51*np.sin(y*.34)
    fold = (.14+.44*palm)*(bell(wrist, 1.49)+.55*bell(wrist-4.1, 1.91))
    fold += .67*palm*bell(y+3.+.017*(z-33.)**2, 1.37)*bell(z-40., 22.)
    fold += .71*palm*bell(z-64.+.31*y-.004*y*y+.44*np.cos(.24*y), 1.18)*bell(y+4., 23.)
    fold += .5*palm*bell(z-78.+.14*y+.008*y*y, 1.32)*bell(y-15., 18.)
    heat, valley = np.zeros((2, len(p)))
    for i, ray in enumerate(rays):
        if i<4:
            _, base, h, _ = ray[0]
            track = y-base*(.33+.67*z/h)-.74*np.sin(.103*z+.9*i)
            tendon = bell(track, 3.2)*bell(z-55., 30.)
            head = bell(y-base, 7.7)*bell(z-h+1.-.092*(y-base), 9.)
            relief += back*(1.07*tendon+1.33*head)
            heat += .68*head
            if i<3:
                valley += bell(y-(base+rays[i+1, 0, 1])*.5, 3.5)*bell(z-h-7., 19.)
        for j in (1, 2):
            centre = ray[j, :3]
            d = p-centre
            axis = unit(unit(ray[j+1, :3]-centre)+unit(centre-ray[j-1, :3]))
            across = d[:, 1] if i<4 else d@unit([-.93, .38, 0.])
            bend = d@axis+.022*across**2+.32*np.sin(.49*across+1.6*i+j)
            window = bell(np.linalg.norm(d, axis=1), ray[j, 3]*1.48)
            line = bell(bend-1.11, 1.)+.67*bell(bend+1.49, .9)+.25*bell(bend-3.3, .81)
            fold += window*line*(.23+.77*bell(across, ray[j, 3]*.89))
            heat += window*.98
    speck = .57*np.sin(.29*x+.147*y)*np.cos(.327*z)+.46*np.cos(.79*x-.48*y+.51*z)
    relief += .53*vein-.54*fold-.41*valley+.048*speck
    p += n*relief[:, None]
    warm = np.clip(heat+.17*fold, 0., 1.)
    shade = .199*(1.-smooth((z-1.)/21.))+.18*fold+.105*valley
    colour = ([.303, .151, .093]+warm[:, None]*[.073, .008, .005]+
              (palm*smooth((z-9.)/25.)*smooth((117.-z)/24.))[:, None]*[.027, .024, .022]-
              vein[:, None]*[.052, .005, .002])
    colour *= (1.-shade+.038*speck)[:, None]
    return np.c_[colour, .53-.091*warm+.018*speck+.031*fold]


def plate(p, f, ray, i):
    # Project onto the finished triangles in the distal bone's own frame.
    # The thumb nail faces outwards, not towards the opposing fingertips.
    axis = unit(ray[-1, :3]-ray[-2, :3])
    direction = [-.47, -.88, 0.] if i==4 else [-1., (.10, .02, -.06, -.15)[i], 0.]
    side = unit(np.cross(axis, direction))
    frame = np.array([side, axis, np.cross(side, axis)])
    origin = ray[-1, :3]-3.2*axis
    local = (p-origin)@frame.T
    near = (abs(local[:, :2])<[12., 13.]).all(1)&(local[:, 2]>1.)&(local[:, 2]<15.)
    a, b, c = local[f[near[f].all(1)]].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = np.cross(u, v)[:, 2]
    count, rings = 40, 12
    angles = np.arange(count)*2.*np.pi/count
    r = np.r_[0., np.repeat(np.linspace(.084, 1., rings), count)]

    def shape(s, power):
        return r*np.r_[0., np.tile(np.sign(s)*abs(s)**power, rings)]

    sx = shape(np.cos(angles), [.61, .57, .64, .69, .58][i])
    sy = shape(np.sin(angles), [.73, .67, .69, .77, .61][i])
    x = sx*[5.22, 5.57, 5.13, 4.31, 6.54][i]*(1.+.052*sy)
    y = (sy-.092*sx*sx+.034*sx)*[6.39, 6.69, 6.2, 5.43, 7.53][i]
    dx, dy = x[:, None]-a[:, 0], y[:, None]-a[:, 1]
    s = (dx*v[:, 1]-dy*v[:, 0])/np.maximum(det, 1.e-10)
    t = (dy*u[:, 0]-dx*u[:, 1])/np.maximum(det, 1.e-10)
    valid = (s>=0)&(t>=0)&(s+t<=1.)&(det>1.e-10)
    bed = np.where(valid, a[:, 2]+s*u[:, 2]+t*v[:, 2], np.inf).min(1)
    assert np.isfinite(bed).all(), ('Incomplete bed', i)
    free = smooth((sy-.762+.047*sx*sx+.024*np.sin(4.*sx+i))*8.)
    moon = smooth((-sy-.61-.29*sx*sx)*7.5)
    rim = smooth((r-.76)/.24)
    lift = .31+.049*sy-.118*sx*sx+.116*free-rim*(.55-.17*free)
    top = np.c_[x, y, bed+lift]
    bottom = np.c_[x, y, bed-.75]
    surface = origin+np.vstack((top, bottom))@frame
    k = np.arange(count)
    loops = 1+k[None, :]+count*np.arange(rings)[:, None]

    def strip(a, b):
        return np.stack((a, b, np.roll(b, -1, axis=-1), a,
                         np.roll(b, -1, axis=-1), np.roll(a, -1, axis=-1)), -1).reshape(-1, 3)

    cap = np.vstack((np.c_[k*0, loops[0], np.roll(loops[0], -1)], strip(loops[:-1], loops[1:])))
    faces = np.vstack((cap, cap[:, ::-1]+len(x), strip(loops[-1], loops[-1]+len(x))))
    colour = [.499, .265, .199]+(.59*free+.18*moon)[:, None]*[.196, .217, .212]
    # Keep the worn margin translucent; only the bed lies under a fold.
    colour *= (1.-.229*smooth((r-.7)/.3)*(1.-.8*free)+.013*np.sin(3.2*x))[:, None]
    return surface, faces, np.tile(np.c_[colour, .339+.045*r], (2, 1)), np.tile(np.c_[x, y]/35., (2, 1))


def fairing(points, faces):
    # Turn the heel normals into the forearm's shaft instead of shading
    # the buried end of the dome as a second, transverse wrist fold.
    n = wrap.normals(points, faces)
    x, _, z = points.T
    palmar = smooth((x-1.)/14.)
    ulnar = n[:, 1]**2
    falloff = smooth((4.+15.*palmar+6.*ulnar-z)/(13.+3.*palmar))
    angle = (.498+palmar*(.104+.213*smooth((z+2.)/8.)))*falloff
    radial = unit(np.c_[n[:, :2], np.zeros(len(n))])
    tilt = np.arcsin(np.clip(n[:, 2], -1., 1.))+angle
    target = radial*np.cos(tilt)[:, None]
    target[:, 2] = np.sin(tilt)
    target[:, 0] -= .225*ulnar*falloff
    weight = smooth((z+25.)/3.)
    return unit(n+(target-n)*weight[:, None])


def build(lib):
    rays = pose()
    p, f = sculpt(rays)
    colour = skin_detail(p, f, rays)
    x, y, z = p.T
    kit = Kit()
    kit.add(p*.001, f, (colour, np.tile([5., 0.], (len(p), 1))),
            np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.)
    for i, ray in enumerate(rays):
        q, t, c, chart = plate(p, f, ray, i)
        kit.add(q*.001, t, (c, np.tile([6., 0.], (len(q), 1))), chart)
    vertices, faces, uv, tags, colours = [np.vstack(part) for part in zip(*kit.parts)]
    lib.add('SM_ScullHand', 'M_Stride', vertices, faces, uv=uv, uv1=tags,
            c=colours, n=fairing(vertices*1000., faces), nanite=False, collision=False)


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: scull.py OUTPUT')
    lib = Assets(sys.argv[1])
    build(lib)
    lib.commit()
