"""Wide ceramic power grasp. Right-space wrist; +X palm, -Y thumb, +Z distal.
Mirror local Y for the left hand. Dimensions in millimetres until transfer.
"""
import sys
import numpy as np
from assets import Assets, block, mesh
from hand import smooth, unit
import coxswain
import wrap


# Open the proximal joints and oppose the thumb farther round the barrel.
# Retain the link lengths, pad radii, and closed wrist of the other grips.
GRASP = np.array([
    [[5., -27., 89.], [45., -31., 109.], [69., -31., 101.], [84., -30., 84.]],
    [[1., -6.6, 90.5], [46., -8., 108.7], [73., -8., 99.], [85., -7., 77.]],
    [[3., 14., 87.], [42., 15., 108.], [66., 15., 101.], [82., 14., 84.]],
    [[4., 31., 82.], [34., 36., 106.], [55., 35., 105.5], [70., 35., 94.]],
    [[21., -25., 30.], [48., -35., 23.], [75., -35., 34.], [87., -30., 65.]]])


def crown(x, y, z):
    # Upper and lower tapers meet at the waist of the ceramic. Seat the
    # wrist 4 mm below centre; leave room for chords across loaded pads.
    h = -4.-y
    radius = np.interp(h, [-79., -38., 26., 87.], [32., 33., 32., 31.])
    return np.hypot(x-47., z-67.)-radius-.15


def fairing(points, faces):
    # The closed heel intersects a bent, elliptical wrist. At that seam
    # shade toward the sleeve's tangent, not around the buried dome.
    n = wrap.normals(points, faces)
    along = unit([.415, -.18, .89])
    across = unit(np.cross([0., 1., 0.], along))
    width = np.cross(along, across)
    radial = np.outer(points@across, across) + np.outer(points@width, width)*(.76**2)
    taper = .36-.45*smooth((-points@along-4.)/7.)
    target = unit(unit(radial)+np.outer(taper, along))
    blend = smooth((17.-points[:, 2])/12.)*smooth((np.linalg.norm(radial, axis=1)-7.)/6.)
    blend *= smooth((np.sum(target*n, axis=1)-.10)/.35)
    return unit(n+.97*blend[:, None]*(target-n))


def build(lib):
    rays = coxswain.articulate(GRASP)
    p, f = coxswain.sculpt(rays, crown)
    colour = coxswain.detail(p, f, rays, crown)
    x, y, z = p.T
    uv = np.c_[x+.449*y-.23*z, z+.413*y-.064*x]/92.
    parts = [(p, f, colour, uv)]+[coxswain.nail(p, f, rays, i) for i in range(5)]
    vertices, triangles, colours, charts = zip(*parts)
    offsets = np.cumsum([0]+[len(a) for a in vertices[:-1]])
    points = np.vstack(vertices)
    faces = np.vstack([t+o for t, o in zip(triangles, offsets)])
    tags = np.vstack([np.tile([5. if i==0 else 6., 0.], (len(a), 1))
                      for i, a in enumerate(vertices)])
    lib.add('SM_CrankHand', 'M_Stride', points*.001, faces, n=fairing(points, faces),
            uv=np.vstack(charts), uv1=tags, c=np.vstack(colours))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: crankhand.py OUTPUT')
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
