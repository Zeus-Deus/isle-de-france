"""Right cylindrical power grasp. Wrist at zero; +Z distal, +X palmar.
Dimensions in mm until transfer. Thumb crosses the index towards the middle.
"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from assets import Assets, block, mesh
from hand import smooth, union, segment, unit


# MCP, PIP, DIP and pulp, each with a soft-tissue radius. The ulnar side
# of the arch rolls forward under the load; the short finger curls less.
DIGITS = np.array([
    [[2., -27., 85., 12.1], [44., -28.8, 98., 9.55],
     [56., -28.6, 76., 8.6], [41., -26.7, 59., 7.94]],
    [[-.1, -6.6, 90.5, 12.7], [47., -7.2, 99., 10.03],
     [56., -8.2, 72., 9.1], [36., -6.8, 57.8, 8.31]],
    [[3., 14., 85., 11.9], [46., 13.7, 96.6, 9.14],
     [55.6, 12.2, 73., 8.45], [38.8, 12.7, 58., 7.85]],
    [[7., 31., 76., 10.4], [41., 32.5, 95., 8.02],
     [53.8, 31.6, 77.8, 7.53], [46., 30.1, 62., 6.94]],
    [[11., -20., 26., 16.9], [33., -35.6, 36.8, 12.27],
     [59., -35., 44.2, 10.6], [75., -13., 64., 9.55]]])


def sculpt():
    start = np.array([-31.3, -54.7, -23.6])
    step = .94
    x, y, z = [a.astype('f') for a in np.ogrid[tuple(
        slice(a, b, step) for a, b in zip(start, [91., 51., 119.]))]]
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
    for i, ray in enumerate(DIGITS.astype('f')):
        field = None
        for j, (a, b) in enumerate(zip(ray, ray[1:])):
            # Slight waist between the bony heads, fuller on the pad side.
            mid = (a+b)*.5
            mid[3] *= (.85, .89, .93)[j] if i<4 else .97
            for u, v in ((a, mid), (mid, b)):
                d = segment(u[:3], v[:3], u[3], v[3], (x, y, z))
                field = d if field is None else union(field, d, 2.4)
        blend = 1.1 + (8. if i<4 else 10.)*smooth((29.-x)/13.)
        skin = union(skin, field, blend)

    # Compress the pads at the bore, easing towards the collars at each end.
    radius = 12.08 + .54*smooth((abs(y)-32.)/6.)
    skin = -union(-skin, np.hypot(x-34., z-77.)-radius, 2.2)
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
    # the thumb contact after polygonisation to keep a clean crease.
    x, y, z = p.T
    x *= 1.-.084*np.exp(-((z-13.)/17.)**2)
    y *= 1.-.107*np.exp(-((z-5.)/18.)**2)
    x *= 1.+.096*np.exp(-((z+6.)/7.)**2)
    y *= 1.+.099*np.exp(-((z+7.)/7.)**2)
    return p, f


def detail(p, f):
    a, b, c = p[f].transpose(1, 0, 2)
    n = mesh.unit(mesh.accum(len(p), f, np.cross(b-a, c-a)))
    x, y, z = p.T
    folds, flush, cords = np.zeros((3, len(p)))
    for i, ray in enumerate(DIGITS):
        for j in (0, 1, 2):
            centre = ray[j, :3]
            d = p-centre
            window = np.exp(-(d*d).sum(1)/(ray[j, 3]*1.49)**2)
            if j==0:
                flush += window*.82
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
    r = np.hypot(x-34., z-77.)
    stipple = .61*np.sin(.29*x+.147*y)*np.cos(.327*z)+.46*np.cos(.79*x-.48*y+.51*z)
    p += n*(1.28*cords+.59*vein-.58*folds+.082*stipple)[:, None]*smooth((r-12.4)/3.)[:, None]
    r = np.hypot(x-34., z-77.)
    factor = np.maximum(1., (12.08+.54*smooth((abs(y)-32.)/6.))/r)
    x[:] = 34.+(x-34.)*factor
    z[:] = 77.+(z-77.)*factor
    # Oppose the index and middle fingers with the pulp, not the nail.
    # The compressed sliver of air keeps both outer shells legible.
    thumb = np.minimum.reduce([segment(a[:3], b[:3], a[3], b[3], p.T)
                               for a, b in zip(DIGITS[4], DIGITS[4, 1:])])
    pulp = (thumb<1.) & (x>60.) & (z>47.)
    rest = cKDTree(p[(thumb>1.) & (x>46.) & (z>50.)])
    move = smooth((x[pulp]-60.)/9.)*smooth((z[pulp]-47.)/10.)
    push = move[:, None]*unit([-.82, .09, .58])
    lo, hi = 0., 4.
    for _ in range(12):
        mid = (lo+hi)*.5
        if rest.query(p[pulp]+mid*push)[0].min()>.47:
            lo = mid
        else:
            hi = mid
    p[pulp] += lo*push
    # Same linear pigment and wrist falloff as the exposed forearm. Warmer
    # knuckles, pale compression patches, soft occlusion inside the grip.
    warm = np.clip(flush+.23*folds, 0., 1.)
    contact = 1.-smooth((r-12.1)/4.)
    shadow = .199*(1.-smooth((z-1.)/21.))+.17*(1.-smooth((r-13.)/9.))
    colour = ([.303, .151, .093] + warm[:, None]*[.073, .008, .005] +
              contact[:, None]*[.036, .037, .033] - vein[:, None]*[.055, .004, .002])
    colour *= (1.-shadow+.042*stipple-.28*folds)[:, None]
    return np.c_[colour, .53-.091*warm+.018*stipple+.031*folds]


def nail(p, f, i):
    # Project onto the triangulated dorsal bed along the local plate normal.
    # Choose the hit nearest the bone: the thumb can occlude the index.
    ray = DIGITS[i]
    along = unit(ray[-1, :3]-ray[-2, :3])
    normal = [1., -.57, -.17] if i==4 else [1., .042*(i-1.), -1.]
    side = unit(np.cross(along, normal))
    back = np.cross(side, along)
    frame = np.array([side, along, back])
    origin = ray[-1, :3]-along*2.7
    local = (p-origin)@frame.T
    close = (np.abs(local[:, :2])<[11., 12.]).all(1)&(local[:, 2]>1.)&(local[:, 2]<14.)
    a, b, c = local[f[close[f].all(1)]].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = np.cross(u, v)[:, 2]
    n = 48
    angle = np.arange(n)*2.*np.pi/n
    radius = np.r_[0., np.repeat(np.linspace(.07, 1., 15), n)]
    def shape(s, power):
        return radius*np.r_[0., np.tile(np.sign(s)*abs(s)**power, 15)]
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
    lift = .56-.21*radius**2-.59*smooth((radius-.78)*4.54)+.25*edge
    top = np.c_[x, y, bed+lift]
    base = np.c_[x, y, bed-.95]
    plate = origin+np.vstack((top, base))@frame
    k = np.arange(n)
    rings = 1+k[None, :]+n*np.arange(15)[:, None]
    def strip(a, b):
        return np.stack((a, b, np.roll(b, -1, axis=-1), a,
                         np.roll(b, -1, axis=-1), np.roll(a, -1, axis=-1)), -1).reshape(-1, 3)
    cap = np.vstack((np.c_[k*0, rings[0], np.roll(rings[0], -1)], strip(rings[:-1], rings[1:])))
    faces = np.vstack((cap, cap[:, ::-1]+len(x), strip(rings[-1], rings[-1]+len(x))))
    tone = [.516, .283, .212]+(.54*edge+.27*moon)[:, None]*[.198, .218, .225]
    tone *= (1.-.255*smooth((radius-.745)*4.)+.017*np.sin(3.2*x))[:, None]
    colour = np.c_[tone, .339+.036*radius]
    return plate, faces, np.tile(colour, (2, 1)), np.tile(np.c_[x, y]/35., (2, 1))


def normals(p, f):
    # Correct area weighting at sharp turns under the cuticle, so neither
    # of the incident faces shades across the horizon of its neighbour.
    a, b, c = p[f].transpose(1, 0, 2)
    faces = np.cross(b-a, c-a)
    n = unit(mesh.accum(len(p), f, faces).astype(float))
    flat = unit(faces)
    for _ in range(24):
        dots = np.einsum('ij,ikj->ik', flat, n[f])
        row, corner = np.where(dots<.025)
        if len(row)==0:
            break
        idx = f[row, corner]
        delta = (.04-dots[row, corner])[:, None]*flat[row]
        np.add.at(n, idx, delta)
        n[idx] = unit(n[idx])
    return n


def build(lib):
    p, f = sculpt()
    colour = detail(p, f)
    x, y, z = p.T
    uv = np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.
    parts = [(p, f, colour, uv)]+[nail(p, f, i) for i in range(5)]
    vertices, triangles, colours, charts = zip(*parts)
    offsets = np.cumsum([0]+[len(a) for a in vertices[:-1]])
    tags = np.vstack([np.tile([5. if i==0 else 6., 0.], (len(a), 1))
                      for i, a in enumerate(vertices)])
    points = np.vstack(vertices)
    faces = np.vstack([t+o for t, o in zip(triangles, offsets)])
    lib.add('SM_BrakeHand', 'M_Stride', points*.001, faces, n=normals(points, faces),
            uv=np.vstack(charts), uv1=tags, c=np.vstack(colours))


if __name__=='__main__':
    lib = Assets(sys.argv[1])
    build(lib)
    lib.commit()
