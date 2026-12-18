"""Case disc, parallel cradle. As for the rail grip, mirror Y once at placement.

Wrist zero, +X palmar, +Z distal. Millimetres until transfer. In the plane of
the disc the hand advances up and right, 42 degrees from reader's right.
"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes
from assets import Assets, block, mesh
from hand import smooth, union, segment, unit
import coxswain
import wrap


# Sagittal frame pitched into the underside; the thumb stays on the enamel.
IN = np.array([.5, 0., np.sqrt(.75)])
UP = np.array([np.sqrt(.75), 0., -.5])


def cradle():
    rays = wrap.DIGITS.copy()
    lengths = np.linalg.norm(np.diff(rays[:, :, :3], axis=1), axis=2)
    # Heights relative to the dial face and lateral spread, PIP through pulp.
    # Keep the middle and ring loosely parted; the small finger tucks in.
    heights = [[-37., -29., -16.3], [-42., -33., -16.9],
               [-40., -31., -16.1], [-35., -27., -15.2]]
    sides = [[-31., -33., -36.], [-8., -9., -10.],
             [15.3, 15.1, 14.], [37., 39., 39.]]
    for i, ray in enumerate(rays[:4]):
        for j, (h, y) in enumerate(zip(heights[i], sides[i])):
            start = ray[j, :3]
            dh, dy = h-10.-start@UP, y-start[1]
            advance = np.sqrt(lengths[i, j]**2-dh*dh-dy*dy)
            ray[j+1, :3] = start + dh*UP + [0., dy, 0.] + advance*IN
    # Abduct at the saddle, roll across the first web, close the distal link.
    thumb = rays[4]
    for j, target in enumerate([[30., -32., 45.], [48., -30., 66.], [53., -19., 98.]]):
        start = thumb[j, :3]
        thumb[j+1, :3] = start + unit(target-start)*lengths[4, j]
    return rays


def seat(x, y, z):
    # Allow for both bevels, the highest tick, back rings and slotted pin.
    r = np.hypot(183.-x*IN[0]-z*IN[2], y+9.)
    h = 10.+x*UP[0]+z*UP[2]
    face = .89+.41*smooth((r-77.)/2.5)
    back = 10.+2.35*smooth((9.-r)/2.)+.69*smooth((15.-r)/1.9)
    back += .42*smooth((r-13.)/2.)*smooth((20.-r)/1.25)
    back += .42*smooth((r-66.)/1.9)*smooth((77.-r)/1.9)
    shell = np.maximum(np.maximum(r-89., h-face), -h-back)
    shell = np.maximum(shell, (.6*(r-87.)+h-1.3)*.8575)
    shell = np.maximum(shell, (2.3*(r-89.)+h+.75)*.3987)
    return shell-.125


def sculpt(rays):
    step = 1.17
    start = np.array([-31.3, -54.7, -23.6])
    grid = tuple(slice(a, b, step) for a, b in zip(start, [107., 52., 196.]))
    x, y, z = [a.astype('f') for a in np.ogrid[grid]]
    skin = np.full((x.size, y.size, z.size), 1.e3, dtype='f')

    def cushion(o, radii, blend, tilt=0.):
        nonlocal skin
        r = np.sqrt(((x-o[0] - tilt*(z-o[2]))/radii[0])**2 +
                    ((y-o[1])/radii[1])**2 + ((z-o[2])/radii[2])**2)
        skin = union(skin, (r-1.)*min(radii), blend)

    # Same carpal heel and thenar arch as the rail hand. Relax the flexor
    # shelf below the metacarpals and draw out a web under the thumb.
    cushion((0, 0, 12), (21.9, 29., 29.), 9.)
    cushion((-2, 1, 42), (15.3, 34., 48.), 12.)
    cushion((3, 0, 70), (16., 40.3, 26.), 11., .12)
    cushion((6, 22, 43), (15., 16.9, 39.), 10., .11)
    cushion((12, -18, 35), (17.4, 17.8, 29.), 11., .16)
    cushion((5, -24, 62), (15., 14.7, 26.), 8.)
    cushion((11, 2, 83), (11.4, 34., 13.4), 8.)
    cushion((21, -25, 55), (12., 11.6, 19.5), 10., -.26)
    for i, ray in enumerate(rays.astype('f')):
        field = None
        for j, (a, b) in enumerate(zip(ray, ray[1:])):
            mid = (a+b)*.5
            mid[3] *= (.86, .88, .95)[j] if i<4 else (.97, .89, .94)[j]
            for u, v in ((a, mid), (mid, b)):
                d = segment(u[:3], v[:3], u[3], v[3], (x, y, z))
                field = d if field is None else union(field, d, 2.4)
        blend = .64+(8.*smooth((114.-z)/20.) if i<4 else 10.*smooth((44.-x)/17.))
        skin = union(skin, field, blend)
    skin = -union(-skin, seat(x, y, z), 2.85)
    p, f, _, _ = marching_cubes(skin, 0., spacing=(step,)*3,
                                gradient_direction='ascent', allow_degenerate=False)
    p = start+p
    edges = np.vstack([f[:, [i, (i+1)%3]] for i in range(3)])
    adj = coo_matrix((np.ones(len(edges)), edges.T), shape=(len(p),)*2).tocsr()
    count = adj.sum(1).A
    for k in (.54, -.37, .52, -.29, .45, .32):
        p += k*(adj@p/count-p)
    if np.einsum('ij,ij->', p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]]))<0:
        f = f[:, [0, 2, 1]]
    x, y, z = p.T
    x *= 1.-.084*np.exp(-((z-13.)/17.)**2)
    y *= 1.-.107*np.exp(-((z-5.)/18.)**2)
    x *= 1.+.096*np.exp(-((z+6.)/7.)**2)
    y *= 1.+.099*np.exp(-((z+7.)/7.)**2)
    return p, f


def nail_fold(p, ray, i):
    # Raised sidewalls and root, with the germinal bed a shallow barrel.
    # Shape the skin before tracing the rail hand's plates onto it.
    along = unit(ray[-1, :3]-ray[-2, :3])
    normal = [1., -.57, -.17] if i==4 else [-along[2], .042*(i-1.), along[0]]
    side = unit(np.cross(along, normal))
    back = np.cross(side, along)
    d = p-ray[-1, :3]+2.7*along
    u = d@side/[4.93, 5.2, 4.93, 4.08, 6.31][i]
    v = d@along/[5.82, 6.11, 5.64, 4.9, 6.91][i]
    roll = smooth((d@back-2.)/3.)
    root = np.exp(-((v+1.12-.13*u*u)/.21)**2-u**4)
    wall = np.exp(-((abs(u)-1.12)/.21)**2-(v/.87)**4)
    arch = np.exp(-(u/.67)**2-(v/.98)**4)
    return roll*(.42*root+.34*wall+.25*arch)


def complexion(p, f, rays):
    a, b, c = p[f].transpose(1, 0, 2)
    n = mesh.unit(mesh.accum(len(p), f, np.cross(b-a, c-a)))
    x, y, z = p.T
    folds, flush, cords = np.zeros((3, len(p)))
    for i, ray in enumerate(rays):
        cords += nail_fold(p, ray, i)/1.62
        for j in (0, 1, 2):
            centre = ray[j, :3]
            d = p-centre
            window = np.exp(-(d*d).sum(1)/(ray[j, 3]*1.49)**2)
            if j==0:
                flush += window*1.10
                continue
            flow = unit(unit(ray[j+1, :3]-centre) + unit(centre-ray[j-1, :3]))
            across = y-centre[1] if i<4 else d@unit([.5, .84, -.36])
            u = d@flow + .027*across**2 + .38*np.sin(.52*across+.8*i)
            lateral = np.exp(-(across/(ray[j, 3]*.87))**4)
            folds += (.24+.76*lateral)*window*(np.exp(-((u-1.3)/.93)**2) +
                             .72*np.exp(-((u+1.23)/.81)**2) +
                             .24*np.exp(-((u-3.68)/.86)**2))
            flush += 1.37*window
            if i==4:
                # Break the radial silhouette over the two thumb joints.
                raised = smooth((d@unit([.81, -.48, -.35])-2.)/4.)
                cords += .55*raised*np.exp(-(across/8.)**2-((u+.3)/4.3)**2)
                folds += .34*raised*np.exp(-((u+2.6+.3*np.sin(.8*across))/1.08)**2-(across/7.)**2)
        if i<4:
            track = y-ray[0, 1]*(.3+.0083*z) - 1.04*np.sin(z*.09+i)
            cords += np.exp(-(track/2.95)**2-((z-53.)/33.)**2)*smooth((-x-1.)/11.)
            cords += 1.75*np.exp(-((y-ray[0, 1])/6.55)**2-((z-ray[0, 2])/10.)**2)*smooth((8.-x)/12.)
    dorsal = smooth((-x-7.)/10.)
    vein = np.exp(-((y-.17*z-3.*np.cos(.118*z)-3.4)/2.23)**2-((z-30.)/32.)**2)*dorsal
    vein += .62*np.exp(-((y+.34*z-20.+1.06*np.sin(.22*z))/1.8)**2-((z-27.)/17.)**2)*dorsal
    crease = z-5.-.092*y-.64*np.sin(.21*y+.092*x)
    folds += (.41+.36*smooth(x/18.))*(np.exp(-(crease/1.49)**2)+.55*np.exp(-((crease-4.1)/1.44)**2))
    folds += .63*np.exp(-((y+5.+.023*(z-34.)**2)/1.34)**2-((z-33.)/18.)**2)*smooth((x-8.)/10.)
    gap = seat(x, y, z)
    stipple = .61*np.sin(.29*x+.147*y)*np.cos(.327*z)+.46*np.cos(.79*x-.48*y+.51*z)
    p += n*(1.62*cords+.65*vein-.65*folds+.082*stipple)[:, None]*smooth((gap-.35)/3.)[:, None]
    warm = np.clip(flush+.23*folds, 0., 1.)
    contact = 1.-smooth(gap/4.)
    shadow = .199*(1.-smooth((z-1.)/21.))+.17*(1.-smooth((gap-1.)/9.))
    colour = ([.303, .151, .093] + warm[:, None]*[.073, .008, .005] +
              contact[:, None]*[.036, .037, .033] - vein[:, None]*[.055, .004, .002])
    colour *= (1.-shadow+.042*stipple-.28*folds)[:, None]
    return np.c_[colour, .53-.091*warm+.018*stipple+.031*folds]


def build(lib):
    rays = cradle()
    p, f = sculpt(rays)
    colour = complexion(p, f, rays)
    x, y, z = p.T
    uv = np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.
    parts = [(p, f, colour, uv)]+[coxswain.nail(p, f, rays, i) for i in range(5)]
    vertices, triangles, colours, charts = zip(*parts)
    offsets = np.cumsum([0]+[len(a) for a in vertices[:-1]])
    tags = np.vstack([np.tile([5. if i==0 else 6., 0.], (len(a), 1))
                      for i, a in enumerate(vertices)])
    points = np.vstack(vertices)
    faces = np.vstack([t+o for t, o in zip(triangles, offsets)])
    lib.add('SM_DialHand', 'M_Stride', points*.001, faces, n=wrap.normals(points, faces),
            uv=np.vstack(charts), uv1=tags, c=np.vstack(colours))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: etching.py OUTPUT')
    lib = Assets(sys.argv[1])
    build(lib)
    lib.commit()
