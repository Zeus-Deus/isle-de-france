"""Two right power grips. Wrist zero, +Z to knuckles, +X palmar, -Y thumb.

Work in millimetres. Use the same hand measurements, wrist fairing, nail
patterns and pigment as the brake grip. Only the articulation, soft-tissue
loading and the seat impression are specific to these two fittings.
"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from assets import Assets, block, mesh
from hand import smooth, union, segment, unit
import wrap


# Directions given by a set of joint targets. Retain all segment lengths,
# diameter changes along the rays, and the same closed carpal root.
HELM = np.array([
    [[2., -27., 88.], [43., -31., 105.], [59., -30., 85.], [51., -29., 64.]],
    [[0., -6.6, 90.5], [47., -7.8, 100.], [58., -8., 74.], [42., -7., 55.]],
    [[3., 14., 85.], [46., 14.5, 96.], [58., 13., 73.], [43., 13., 56.]],
    [[7., 31., 79.], [41., 35., 94.], [55., 34., 78.], [50., 32., 61.]],
    [[11., -20., 26.], [33., -35.6, 36.8], [59., -35., 44.], [77., -14., 63.]]])

RAIL = np.array([
    [[2., -27., 88.], [44., -31., 101.], [64., -30., 86.], [65., -29., 63.]],
    [[0., -6.6, 90.5], [46., -8., 101.], [66., -8., 81.], [63., -7., 56.]],
    [[3., 14., 85.], [45., 15., 99.], [64., 14., 82.], [63., 14., 59.]],
    [[7., 31., 81.], [41., 36., 98.], [59., 35., 87.], [65., 34., 70.]],
    [[11., -20., 26.], [35., -35., 30.], [61., -35., 35.], [80., -12., 45.]]])


def articulate(target):
    rays = wrap.DIGITS.copy()
    lengths = np.linalg.norm(np.diff(rays[:, :, :3], axis=1), axis=2)
    delta = unit(np.diff(target, axis=1))*lengths[:, :, None]
    rays[:, 0, :3] = target[:, 0]
    rays[:, 1:, :3] = target[:, :1]+np.cumsum(delta, axis=1)
    return rays


def wheel(x, y, z):
    # Cross the hand at 8 degrees, oppose the thumb on the inside of
    # the rim. The smaller proud cast hoop is offset along the spindle.
    slant, roll = np.radians([8., 22.])
    x, z = x-32.7, z-74.
    tangent = y*np.cos(slant)-z*np.sin(slant)
    reach = y*np.sin(slant)+z*np.cos(slant)
    axial = x*np.sin(roll)-reach*np.cos(roll)
    radial = np.hypot(166.-x*np.cos(roll)-reach*np.sin(roll), tangent)-166.
    tyre = np.hypot(radial, axial)-14.5
    ridge = np.hypot(radial, axial+12.)-3.7
    return union(tyre, ridge, 1.24)-.215


# Stations of the two yellow crowns, relative to their own wrist seats.
# The sheer changes along the launch; a simple reflection is not exact.
CROWNS = (
    (1060., [-1143.80, -1133.01, -1122., -1110.97, -1099.78, -1088.20,
             -1075.99, -1062.92, -1048.75, -1033.40, -1017.28, -1000.97, -985.03]),
    (1070., [-1142.81, -1132.29, -1122., -1112.21, -1102.72, -1093.21,
             -1083.35, -1072.82, -1061.29, -1048.56, -1034.99, -1021.03, -1007.16]))
HEIGHT = np.array([897.49, 905.51, 912., 916.80, 920.04, 921.96, 922.78,
                   922.72, 922., 920.77, 918.87, 916.08, 912.15])


def ladder(x, y, z):
    # Padded 42 mm crown swept along both port returns. Six degrees of
    # pronation leaves the wrist above the bar as the body comes up.
    angle = np.radians(6.)
    x, z = x-36.8, z-66.5
    side = x*np.cos(angle)-z*np.sin(angle)
    h = 922.65-x*np.sin(angle)-z*np.cos(angle)
    result = np.inf
    for seat, stations in CROWNS:
        along = -y-seat
        for y0, y1, z0, z1 in zip(stations, stations[1:], HEIGHT, HEIGHT[1:]):
            dy, dz = y1-y0, z1-z0
            t = np.clip(((along-y0)*dy+(h-z0)*dz)/(dy*dy+dz*dz), 0., 1.)
            result = np.minimum(result, (along-y0-t*dy)**2+(h-z0-t*dz)**2)
    return np.sqrt(result+side**2)-21.22


def sculpt(rays, gauge):
    start = np.array([-31.3, -54.7, -23.6])
    step = 1.396
    x, y, z = [a.astype('f') for a in np.ogrid[tuple(
        slice(a, b, step) for a, b in zip(start, [96., 51., 121.]))]]
    skin = np.full((x.size, y.size, z.size), 1.e3, dtype='f')

    def cushion(o, radii, blend, tilt=0.):
        nonlocal skin
        r = np.sqrt(((x-o[0] - tilt*(z-o[2]))/radii[0])**2 +
                    ((y-o[1])/radii[1])**2 + ((z-o[2])/radii[2])**2)
        skin = union(skin, (r-1.)*min(radii), blend)

    # The closed heel retreats into the distal forearm. Keep the two pads
    # on either side of the carpal tunnel distinct from the central basin.
    cushion((0, 0, 12), (21.9, 29., 29.), 9.)
    cushion((-2, 1, 42), (15.3, 34., 48.), 12.)
    cushion((3, 0, 70), (16., 40.3, 26.), 11., .12)
    cushion((6, 22, 43), (15., 16.9, 39.), 10., .11)
    cushion((12, -18, 35), (17.4, 17.8, 29.), 11., .16)
    cushion((5, -24, 62), (15., 14.7, 26.), 8.)
    cushion((15, 2, 84), (14.2, 35., 13.4), 8.)
    for i, ray in enumerate(rays.astype('f')):
        field = None
        for j, (a, b) in enumerate(zip(ray, ray[1:])):
            # Slight waist between the bony heads, fuller on the pad side.
            mid = (a+b)*.5
            mid[3] *= (.85, .89, .93)[j] if i<4 else .97
            for u, v in ((a, mid), (mid, b)):
                d = segment(u[:3], v[:3], u[3], v[3], (x, y, z))
                field = d if field is None else union(field, d, 2.4)
        blend = .72 + (8. if i<4 else 10.)*smooth((29.-x)/13.)
        skin = union(skin, field, blend)

    skin = -union(-skin, gauge(x, y, z), 2.45)
    p, f, _, _ = marching_cubes(skin, 0., spacing=(step,)*3,
                                gradient_direction='ascent', allow_degenerate=False)
    p = start + p
    edges = np.vstack([f[:, [i, (i+1)%3]] for i in range(3)])
    adj = coo_matrix((np.ones(len(edges)), edges.T), shape=(len(p),)*2).tocsr()
    count = adj.sum(1).A
    for k in (.54, -.37, .52, -.29, .45, .32):
        p += k*(adj@p/count-p)
    if np.einsum('ij,ij->', p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]]))<0:
        f = f[:, [0, 2, 1]]
    # Ease the wrist down into the sleeve-side profile, then build out
    # the crease detail after polygonisation.
    x, y, z = p.T
    x *= 1.-.084*np.exp(-((z-13.)/17.)**2)
    y *= 1.-.107*np.exp(-((z-5.)/18.)**2)
    x *= 1.+.096*np.exp(-((z+6.)/7.)**2)
    y *= 1.+.099*np.exp(-((z+7.)/7.)**2)
    return p, f


def oppose(p, rays):
    # The thumb closes from below, over the side of the curled index. Leave
    # a narrow valley between the pads instead of fusing the digits during
    # isosurface extraction. Rotate the last two links about the MCP flexor.
    root = rays[4, 1, :3]
    thumb = np.minimum.reduce([segment(a[:3], b[:3], a[3], b[3], p.T)
                               for a, b in zip(rays[4], rays[4, 1:])])
    moving = (thumb < 1.65) & (p[:, 0] > 39.)
    fixed = cKDTree(p[(thumb >= 1.65) & (p[:, 0] > 38.)])
    fade = smooth((p[moving, 0]-39.)/12.)

    def bend(q, angle):
        x, y, z = (q-root).T
        co, si = np.cos(angle), np.sin(angle)
        return root+np.c_[co*x-si*z, y, si*x+co*z]

    lo, hi = 0., .29
    for _ in range(13):
        trial = (lo+hi)*.5
        if fixed.query(bend(p[moving], trial*fade))[0].min() > .83:
            lo = trial
        else:
            hi = trial
    p[moving] = bend(p[moving], lo*fade)
    rays[4, 2:, :3] = bend(rays[4, 2:, :3], lo)


def detail(p, f, rays, gauge):
    a, b, c = p[f].transpose(1, 0, 2)
    n = mesh.unit(mesh.accum(len(p), f, np.cross(b-a, c-a)))
    x, y, z = p.T
    folds, flush, cords = np.zeros((3, len(p)))
    for i, ray in enumerate(rays):
        for j in (0, 1, 2):
            centre = ray[j, :3]
            d = p-centre
            window = np.exp(-(d*d).sum(1)/(ray[j, 3]*1.49)**2)
            if j==0:
                flush += window*1.10
                continue
            flow = unit(unit(ray[j+1, :3]-centre) + unit(centre-ray[j-1, :3]))
            across = y-centre[1] if i<4 else d@unit([.5, -.8, .2])
            u = d@flow + .027*across**2 + .38*np.sin(.52*across+.8*i)
            lateral = np.exp(-(across/(ray[j, 3]*.87))**4)
            folds += (.24+.76*lateral)*window*(np.exp(-((u-1.3)/.93)**2) +
                             .72*np.exp(-((u+1.23)/.81)**2) +
                             .24*np.exp(-((u-3.68)/.86)**2))
            flush += 1.37*window
        if i<4:
            track = y-ray[0, 1]*(.3+.0083*z) - 1.04*np.sin(z*.09+i)
            cords += np.exp(-(track/2.95)**2-((z-53.)/33.)**2)*smooth((-x-1.)/11.)
            cords += 1.75*np.exp(-((y-ray[0, 1])/6.55)**2-((z-ray[0, 2])/10.)**2)*smooth((8.-x)/12.)
    dorsal = smooth((-x-7.)/10.)
    vein = np.exp(-((y-.17*z-3.*np.cos(.118*z)-3.4)/2.23)**2-((z-30.)/32.)**2)*dorsal
    vein += .62*np.exp(-((y+.34*z-20.+1.06*np.sin(.22*z))/1.8)**2-((z-27.)/17.)**2)*dorsal
    crease = z-5.-.092*y-.64*np.sin(.21*y+.092*x)
    folds += (.41+.36*smooth(x/18.))*(np.exp(-(crease/1.49)**2)+.55*np.exp(-((crease-4.1)/1.44)**2))
    # Curving crease under the thenar pad.
    folds += .63*np.exp(-((y+5.+.023*(z-34.)**2)/1.34)**2-((z-33.)/18.)**2)*smooth((x-8.)/10.)
    gap = gauge(x, y, z)
    stipple = .61*np.sin(.29*x+.147*y)*np.cos(.327*z)+.46*np.cos(.79*x-.48*y+.51*z)
    p += n*(1.62*cords+.65*vein-.65*folds+.082*stipple)[:, None]*smooth((gap-.35)/3.)[:, None]
    # Bunch the fleshy sides towards the middle under load. Keep the
    # dorsal webs open and the nail beds clear of the adjacent fingertip.
    gather = smooth((x-20.)/22.)*smooth((z-53.)/17.)
    y += gather*(1.85*smooth((-y-16.)/11.)-2.25*smooth((y-20.)/12.))
    oppose(p, rays)
    # Compression relief in the pads, not an X/Z stretch of the hand.
    # Push out along the actual local metal gradient after fairing the skin.
    for _ in range(3):
        gap = gauge(x, y, z)
        near = gap < 0.
        if not near.any():
            break
        u = p[near]
        slope = np.array([gauge(*(u+d).T)-gauge(*(u-d).T) for d in np.eye(3)*.035]).T
        p[near] -= unit(slope)*gap[near, None]
    # Same linear pigment and wrist falloff as the exposed forearm. Warmer
    # knuckles, pale compression patches, soft occlusion inside the grip.
    warm = np.clip(flush+.23*folds, 0., 1.)
    contact = 1.-smooth(gap/4.)
    shadow = .199*(1.-smooth((z-1.)/21.))+.17*(1.-smooth((gap-1.)/9.))
    colour = ([.303, .151, .093] + warm[:, None]*[.073, .008, .005] +
              contact[:, None]*[.036, .037, .033] - vein[:, None]*[.055, .004, .002])
    colour *= (1.-shadow+.042*stipple-.28*folds)[:, None]
    return np.c_[colour, .53-.091*warm+.018*stipple+.031*folds]


def nail(p, f, rays, i):
    # Project onto the triangulated dorsal bed along the local plate normal.
    # Choose the hit nearest the bone: the thumb can occlude the index.
    ray = rays[i]
    along = unit(ray[-1, :3]-ray[-2, :3])
    normal = [1., -.57, -.17] if i==4 else [-along[2], .042*(i-1.), along[0]]
    side = unit(np.cross(along, normal))
    back = np.cross(side, along)
    frame = np.array([side, along, back])
    origin = ray[-1, :3]-along*2.7
    local = (p-origin)@frame.T
    close = (np.abs(local[:, :2])<[11., 12.]).all(1)&(local[:, 2]>1.)&(local[:, 2]<14.)
    a, b, c = local[f[close[f].all(1)]].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = np.cross(u, v)[:, 2]
    n = 32
    angle = np.arange(n)*2.*np.pi/n
    radius = np.r_[0., np.repeat(np.linspace(.07, 1., 10), n)]
    def shape(s, power):
        return radius*np.r_[0., np.tile(np.sign(s)*abs(s)**power, 10)]
    sx, sy = shape(np.cos(angle), .67), shape(np.sin(angle), .74)
    w = [4.93, 5.2, 4.93, 4.08, 6.31][i]
    h = [5.82, 6.11, 5.64, 4.9, 6.91][i]
    x, y = sx*w*(1.+.042*sy), sy*h+.61*sx**2
    dx, dy = x[:, None]-a[:, 0], y[:, None]-a[:, 1]
    s = (dx*v[:, 1]-dy*v[:, 0])/np.maximum(det, 1.e-10)
    t = (dy*u[:, 0]-dx*u[:, 1])/np.maximum(det, 1.e-10)
    valid = (s>=0)&(t>=0)&(s+t<=1.)&(det>1.e-10)
    bed = np.where(valid, a[:, 2]+s*u[:, 2]+t*v[:, 2], np.inf).min(1)
    assert np.isfinite(bed).all(), ('Incomplete bed', i)
    edge = smooth((sy-.744+.08*sx*sx)*6.)
    moon = smooth((-sy-.61+.07*np.cos(5*sx))*5.)
    lift = .47-.15*radius**2-.55*smooth((radius-.78)*4.54)+.225*edge
    top = np.c_[x, y, bed+lift]
    base = np.c_[x, y, bed-.95]
    plate = origin+np.vstack((top, base))@frame
    k = np.arange(n)
    rings = 1+k[None, :]+n*np.arange(10)[:, None]
    def strip(a, b):
        return np.stack((a, b, np.roll(b, -1, axis=-1), a,
                         np.roll(b, -1, axis=-1), np.roll(a, -1, axis=-1)), -1).reshape(-1, 3)
    cap = np.vstack((np.c_[k*0, rings[0], np.roll(rings[0], -1)], strip(rings[:-1], rings[1:])))
    faces = np.vstack((cap, cap[:, ::-1]+len(x), strip(rings[-1], rings[-1]+len(x))))
    tone = [.516, .283, .212]+(.54*edge+.27*moon)[:, None]*[.198, .218, .225]
    tone *= (1.-.255*smooth((radius-.745)*4.)+.017*np.sin(3.2*x))[:, None]
    colour = np.c_[tone, .339+.036*radius]
    return plate, faces, np.tile(colour, (2, 1)), np.tile(np.c_[x, y]/35., (2, 1))


def grip(lib, name, target, gauge):
    rays = articulate(target)
    p, f = sculpt(rays, gauge)
    colour = detail(p, f, rays, gauge)
    x, y, z = p.T
    uv = np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.
    parts = [(p, f, colour, uv)]+[nail(p, f, rays, i) for i in range(5)]
    vertices, triangles, colours, charts = zip(*parts)
    offsets = np.cumsum([0]+[len(a) for a in vertices[:-1]])
    tags = np.vstack([np.tile([5. if i==0 else 6., 0.], (len(a), 1))
                      for i, a in enumerate(vertices)])
    points = np.vstack(vertices)
    faces = np.vstack([t+o for t, o in zip(triangles, offsets)])
    lib.add(name, 'M_Stride', points*.001, faces, n=wrap.normals(points, faces),
            uv=np.vstack(charts), uv1=tags, c=np.vstack(colours))


def build(lib):
    grip(lib, 'SM_HelmHand', HELM, wheel)
    grip(lib, 'SM_RailHand', RAIL, ladder)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: coxswain.py OUTPUT')
    lib = Assets(sys.argv[1])
    build(lib)
    lib.commit()
