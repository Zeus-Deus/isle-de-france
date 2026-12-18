"""Left pull in three beats: fan, cup, hook. Right-space wrist coordinates,
+X palmar, -Y thumb, +Z distal. Mirror local Y only. Millimetres to export.
"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
from assets import Assets, block, mesh
from hand import smooth, union, segment, unit


# Fixed inter-joint distances and pad radii of the bare hand.
LENGTHS = np.array([
    [44.0027271882096, 25.06072624645982, 22.751043932092436],
    [47.86460069821956, 28.478061731796284, 24.5682722225231],
    [44.53818586336897, 25.521951336055785, 22.52753870266346],
    [38.977557645393844, 21.45903073300376, 17.68417371550053],
    [29.0516780926679, 27.039230758288966, 33.64580211556859]])
RADII = np.array([[12.1, 9.55, 8.6, 7.94], [12.7, 10.03, 9.1, 8.31],
                  [11.9, 9.14, 8.45, 7.85], [10.4, 8.02, 7.53, 6.94],
                  [16.9, 12.27, 10.6, 9.55]])
# Abduct along the post before opposing from the heel. The thumb cannot
# take the direct path from the open web to the loaded index.
THUMB = np.array([
    [[10.94, -18.36, 27.06], [10.87, -47.19, 23.58],
     [10.74, -70.38, 37.49], [14.94, -86.59, 66.67]],
    [[13.72, -20.67, 28.91], [13.21, -44.85, 12.82],
     [18.24, -71.34, 10.84], [41.18, -88.25, 28.73]],
    [[18.01, -22.72, 29.99], [28.93, -45.01, 14.89],
     [51.69, -59.12, 11.17], [73.89, -68.39, 34.69]]])
# Wrist standoff from the loaded seat along minus palm X.
STOPS = (15., 12., 6., 0.)


def articulate(beat):
    # Flexion measured in the plane normal to the ceramic. The two
    # ulnar fingers lead, while the index stays extended a little longer.
    u = np.array([[.180, .240, .297, .350],
                  [.415, .486, .555, .626],
                  [.690, .750, .805, .850]])[beat, :, None]

    def mix(a, b):
        return np.array(a)*(1.-u) + np.array(b)*u
    roots = mix([[1., -29., 86.], [-1., -7.2, 90.5], [1., 13.2, 86.], [4.8, 31.7, 77.]],
                [[5., -27., 89.], [1., -6.6, 90.5], [3., 14., 87.], [4., 31., 82.]])
    angle = np.radians(mix([[1.43, 8.49, 16.61], [1.92, 11.75, 18.52],
                            [5.93, 14.76, 24.67], [8.41, 19.91, 28.03]],
                           [[63.43, 108.43, 138.58], [67.98, 109.76, 151.39],
                            [61.70, 106.26, 136.74], [51.34, 91.36, 127.48]]))
    spread = mix([[.1, -.9, .7], [-.3, -.4, .4], [-.1, .2, -.4], [.5, 1., -.4]],
                 [[-3.92, 0., 1.], [-1.38, 0., .98], [1.01, 0., -.97], [5.03, -1.02, 0.]])
    spread[:, 0] += (1.0, .74, .36)[beat]*np.array([-2.2, -.43, .52, 1.8])
    reach = np.sqrt(LENGTHS[:4]**2-spread**2)
    fingers = np.stack((reach*np.sin(angle), spread, reach*np.cos(angle)), axis=-1)
    thumb = THUMB[beat]
    delta = np.vstack((fingers, (unit(np.diff(thumb, axis=0))*LENGTHS[4, :, None])[None]))
    rays = np.empty((5, 4, 4))
    rays[:, 0, :3] = np.vstack((roots, thumb[0]))
    rays[:, 1:, :3] = rays[:, :1, :3]+np.cumsum(delta, axis=1)
    rays[:, :, 3] = RADII
    return rays


def envelope(beat):
    # Compress only the pad surfaces, against the entire short wrist slide.
    def gap(x, y, z):
        radius = np.interp(-4.-y, [-79., -38., 26., 87., 113.], [32., 33., 32., 31., 32.])
        dx = x-47.
        dx = dx-np.clip(dx, STOPS[beat+1], STOPS[beat])
        return np.hypot(dx, z-67.)-radius-.80
    return gap


def sculpt(rays, gauge):
    start = np.array([-31.3, -113.2, -23.6])
    step = 1.596
    x, y, z = [a.astype('f') for a in np.ogrid[tuple(
        slice(a, b, step) for a, b in zip(start, [105., 52., 192.]))]]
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
                field = d if field is None else union(field, d, 2.4 if i<4 else 3.85)
        if i==4:
            # Ease the first web into the abducted thumb, clear of the IP.
            a = ray[1, :3] + [-1., 1., 9.]
            web = segment([9., -29., 48.], a, 8.6, 6.7, (x, y, z))
            field = union(field, web, 7.5)
        fade = smooth((29.-x)/13.)*smooth((113.-z)/16.)
        blend = .56 + (8. if i<4 else 10.)*fade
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
    wrist = smooth((y+47.)/14.)
    x *= 1.-.084*wrist*np.exp(-((z-13.)/17.)**2)
    y *= 1.-.107*wrist*np.exp(-((z-5.)/18.)**2)
    x *= 1.+.096*wrist*np.exp(-((z+6.)/7.)**2)
    y *= 1.+.099*wrist*np.exp(-((z+7.)/7.)**2)
    return p, f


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
    # Compression relief in the pads, not an X/Z stretch of the hand.
    # Push out along the actual local ceramic gradient after fairing the skin.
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


def nail(p, f, rays, i, beat):
    # Project onto the triangulated dorsal bed along the local plate normal.
    # Choose the hit nearest the bone: the thumb can occlude the index.
    ray = rays[i]
    along = unit(ray[-1, :3]-ray[-2, :3])
    thumb_normal = [[-.77, -.91, -.19], [.13, -.74, -1.], [.92, -.59, -.62]][beat]
    normal = thumb_normal if i==4 else [-along[2], .042*(i-1.), along[0]]
    side = unit(np.cross(along, normal))
    back = np.cross(side, along)
    frame = np.array([side, along, back])
    origin = ray[-1, :3]-along*2.7
    local = (p-origin)@frame.T
    close = (np.abs(local[:, :2])<[11., 12.]).all(1)&(local[:, 2]>1.)&(local[:, 2]<14.)
    a, b, c = local[f[close[f].all(1)]].transpose(1, 0, 2)
    u, v = b-a, c-a
    det = np.cross(u, v)[:, 2]
    n = 28
    angle = np.arange(n)*2.*np.pi/n
    radius = np.r_[0., np.repeat(np.linspace(.07, 1., 8), n)]

    def shape(s, power):
        return radius*np.r_[0., np.tile(np.sign(s)*abs(s)**power, 8)]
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
    rings = 1+k[None, :]+n*np.arange(8)[:, None]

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


def fairing(points, faces):
    # The closed heel intersects a bent, elliptical wrist. At that seam
    # shade toward the sleeve's tangent, not around the buried dome.
    n = normals(points, faces)
    along = unit([.415, -.18, .89])
    across = unit(np.cross([0., 1., 0.], along))
    width = np.cross(along, across)
    radial = np.outer(points@across, across) + np.outer(points@width, width)*(.76**2)
    taper = .36-.45*smooth((-points@along-4.)/7.)
    target = unit(unit(radial)+np.outer(taper, along))
    blend = smooth((17.-points[:, 2])/12.)*smooth((np.linalg.norm(radial, axis=1)-7.)/6.)
    blend *= smooth((points[:, 1]+46.)/13.)
    blend *= smooth((np.sum(target*n, axis=1)-.10)/.35)
    return unit(n+.97*blend[:, None]*(target-n))


def make(lib, beat):
    rays = articulate(beat)
    gauge = envelope(beat)
    p, f = sculpt(rays, gauge)
    colour = detail(p, f, rays, gauge)
    x, y, z = p.T
    uv = np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.
    parts = [(p, f, colour, uv)]+[nail(p, f, rays, i, beat) for i in range(5)]
    vertices, triangles, colours, charts = zip(*parts)
    offsets = np.cumsum([0]+[len(a) for a in vertices[:-1]])
    points = np.vstack(vertices)
    faces = np.vstack([t+o for t, o in zip(triangles, offsets)])
    tags = np.vstack([np.tile([5. if i==0 else 6., 0.], (len(a), 1))
                      for i, a in enumerate(vertices)])
    lib.add(f'SM_TakeHold{beat+1}', 'M_Stride', points*.001, faces, n=fairing(points, faces),
            uv=np.vstack(charts), uv1=tags, c=np.vstack(colours), nanite=False, collision=False)


def build(lib):
    for beat in range(3):
        make(lib, beat)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: closing.py OUTPUT')
    library = Assets(sys.argv[1])
    build(library)
    library.commit()