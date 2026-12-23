"""Bare right hand for the tilted waxed uprights of the filter sling.

Author in wrist-local mm (+X palm, -Y thumb, +Z distal). Mirror Y *and*
use the reflected proper basis on the left. Usage: bearhand.py OUTPUT.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets
from hand import smooth, unit
import closing
import coxswain
import scull


# Outboard offsets at entry, each mesh change and the end of closure.
STOPS = (84., 28., 18., 5., 0., 0.)
GRIP = np.array([
    [[3., -27., 89.], [45., -31.5, 102.], [68., -31., 92.], [62., -30., 70.]],
    [[1., -6.6, 90.5], [48., -8., 98.], [65., -8., 75.], [55., -8., 53.]],
    [[3., 14., 86.], [46., 14., 98.], [64., 14., 80.], [59., 14., 58.]],
    [[6., 31., 80.], [42., 35., 96.], [60., 35., 84.], [63., 34., 67.]],
    [[19., -22., 27.], [39., -37., 42.], [66., -36., 41.], [84., -14., 65.]]])
THUMBS = np.array([
    [[11., -20., 26.], [12., -48., 30.], [14., -72., 42.], [29., -74., 73.]],
    [[12., -21., 26.], [14., -49., 16.], [19., -75., 16.], [45., -73., 34.]],
    [[13., -21., 26.], [25., -45., 21.], [46., -62., 22.], [68., -46., 42.]]])


# Seconds from open staging; hold both hands on the final seat before lift.
# Traverse in reverse only after landing. Meshes step; only the wrist moves.
TIMES = (0., .145, .216, .290, .360, .460)
SPEED = (0., -220., -166., -112., 0., 0.)  # mm/s


def sample(age):
    """Mesh index (0 = ScullHand) and smooth outboard wrist offset in mm."""
    age = min(max(age, 0.), TIMES[-1])
    i = min(4, int(np.searchsorted(TIMES, age, side='right'))-1)
    span = TIMES[i+1]-TIMES[i]
    t = (age-TIMES[i])/span
    d = STOPS[i]+(STOPS[i+1]-STOPS[i])*t*t*(3.-2.*t)
    return i, d+span*t*(1.-t)*((1.-t)*SPEED[i]-t*SPEED[i+1])


def seat(side, outside=0.):
    """Wrist origin (m), proper rotation (columns), local scale in sling space."""
    s, c = np.sin(np.deg2rad(14.)), np.cos(np.deg2rad(14.))
    up, ahead = np.array([s, 0., c]), np.array([c, 0., -s])
    wrist = [0., side*(224.+outside), 94.] - 10.3*up - 70.*ahead
    return wrist*.001, np.column_stack(([0., -side, 0.], -side*up, ahead)), (1., side, 1.)


def articulate(beat):
    """Close the little finger first; the thumb circles the near edge last."""
    if beat == 4:
        return coxswain.articulate(GRIP)
    t = np.array([[.218, .218, .243, .274], [.462, .451, .484, .521],
                  [.721, .703, .735, .782]])[beat-1, :, None]
    first = scull.pose()[:4, :, :3]
    last = coxswain.articulate(GRIP)[:4, :, :3]
    a, b = np.diff(first, axis=1), np.diff(last, axis=1)
    closed = np.unwrap(np.arctan2(b[:, :, 0], b[:, :, 2]), axis=1)
    bend = (1.-t)*np.arctan2(a[:, :, 0], a[:, :, 2])+t*closed
    spread = (1.-t)*a[:, :, 1]+t*b[:, :, 1]
    spread[:, 0] += (1.-t[:, 0])*[-2., -.5, .45, 2.]
    reach = np.sqrt(closing.LENGTHS[:4]**2-spread**2)
    delta = np.stack((reach*np.sin(bend), spread, reach*np.cos(bend)), axis=-1)
    aim = GRIP.copy()
    aim[:4, 0] = (1.-t)*first[:, 0]+t*last[:, 0]
    aim[:4, 1:] = aim[:4, :1]+np.cumsum(delta, axis=1)
    aim[4] = THUMBS[beat-1]
    return coxswain.articulate(aim)


def envelope(beat):
    # Sweep the entire slide for this pose. Round the underside where the
    # thumb pad flattens under the lip. Allow for chords across the barrel.
    def gap(x, y, z):
        dx = x-38.
        r = np.hypot(dx-np.clip(dx, STOPS[beat+1], STOPS[beat]), z-70.)
        h = 83.7-y
        neck = 17.28+.86*smooth((h-124.)/3.)
        barrel = np.maximum(r-neck, h-131.)
        # Extend the loaded lip by a chord beyond its visible edge.
        lip = 26. if beat == 4 else 24.
        cap = np.maximum(r-lip, np.maximum(130.1-h, h-145.))
        return np.minimum(barrel, cap)-.24
    return gap


def relief(p, f, rays, gauge, beat):
    # Tendons stand out most over the metacarpal heads under tension;
    # relax the parallel ridges over the back of the hand. Feather the
    # proximal dome out to the oval section of the open wrist.
    raw = p.copy()
    colour = closing.detail(p, f, rays, gauge)
    x, y, z = p.T
    dorsal = smooth((-x-2.)/8.)*smooth((z-8.)/16.)
    ease = dorsal*(1.-smooth((z-57.)/30.))
    p += (.66*ease+.33*dorsal*smooth((z-58.)/26.))[:, None]*(raw-p)
    for i, (_, b, c, r) in enumerate(rays[:4, 0]):
        head = np.exp(-((y-b)/(.70*r))**2-((z-c)/(.89*r))**2)
        peak = head*dorsal*(.45+.23*beat)
        x -= (.61, .79, .58, .38)[i]*peak
        colour[:, :3] += peak[:, None]*[.012, .009, .008]
    wrist = 1.-smooth((z-6.)/22.)
    root = wrist*smooth((y+39.)/12.)*smooth((27.-x)/12.)
    x -= root*(2.45-.122*x-3.45*smooth((-z-3.)/13.))
    y *= 1.-.058*wrist*smooth((y+39.)/11.)
    y -= .61*root
    z += .27*np.minimum(z, 0.)
    return colour


def nail(p, f, ray, i, beat, gauge, pigment):
    # Use the open hand's asymmetric, unpainted plates. Work in a distal
    # frame so the projection follows a wrapped fingertip, not the wrist.
    axis = unit(ray[-1, :3]-ray[-2, :3])
    if i == 4:
        dorsal = [(-.35, -1., -.28), (.27, -.8, -.72), (.72, -.74, -.56),
                  (.95, -.5, -.35)][beat-1]
        side = unit(np.cross(axis, dorsal))
        x = -.47*np.cross(side, axis)+.88*side
    else:
        x = np.cross([0., 1., 0.], axis)
    frame = np.array([unit(x), unit(np.cross(axis, x)), axis])
    # The pulp bears the load. Taper only the free walls and flatten the
    # dorsal bed into the lateral folds, leaving room for the cuticle.
    back = unit(np.cross(side, axis)) if i == 4 else unit(-frame[0]+(.10, .02, -.06, -.15)[i]*frame[1])
    across = unit(np.cross(axis, back))
    d = p-ray[-1, :3]
    u, v, h = d@across, d@axis, d@back
    radius = ray[-1, 3]
    reach = smooth((v+18.)/12.)*smooth((radius+1.-v)/4.)
    reach *= smooth((radius+2.-np.hypot(u, h))/2.)*smooth((gauge(*p.T)-.7)/3.)
    top = reach*smooth(h/(radius*.56))
    groove = np.exp(-((abs(u)-.69*radius)/1.44)**2)
    width = (.046+.025*top)*reach*u
    p -= np.outer(width, across)
    p -= np.outer(top*(.105*h-.53*groove), back)
    pigment[:, :3] *= (1.-.085*top*groove)[:, None]
    local = ray.copy()
    local[:, :3] = ray[:, :3]@frame.T
    plate, faces, colour, _ = scull.plate(p@frame.T, f, local, i)
    # Do not average the visible plate's tangent frame across the sharp
    # return into the bed. The two halves are scull.plate's top and base.
    wall = np.ptp((faces < len(plate)//2).astype(int), axis=1)>0
    rim, inverse = np.unique(faces[wall].ravel(), return_inverse=True)
    faces[wall] = len(plate)+inverse.reshape(-1, 3)
    return np.vstack((plate, plate[rim]))@frame, faces, np.vstack((colour, colour[rim]))


def charts(p, f, parts):
    # Split the six projection directions rather than collapsing edge-on
    # triangles or folding both sides of a nail onto the same tangent.
    a, b, c = p[f].transpose(1, 0, 2)
    face = np.cross(b-a, c-a)
    axis = np.argmax(abs(face), axis=1)
    chart = axis+3*(face[np.arange(len(f)), axis]<0.)
    code, index = np.unique((chart[:, None]*len(p)+f).ravel(), return_inverse=True)
    chart, ids = np.divmod(code, len(p))
    # Centre each plate separately, retaining the two grain scales of
    # the open hand. Keep small cuticle triangles stable at half precision.
    tex = np.vstack([(q-q.mean(0))/(35. if i else 92.)
                     for i, (q, _, _) in enumerate(parts)])
    u = tex[ids, (chart+1)%3]
    v = tex[ids, (chart+2)%3]*np.where(chart<3, 1., -1.)
    return ids, index.reshape(f.shape), np.c_[u, v]


def make(lib, beat):
    rays = articulate(beat)
    gauge = envelope(beat)
    skin, faces = closing.sculpt(rays, gauge)
    colour = relief(skin, faces, rays, gauge, beat)
    if beat == 4:
        # Roll the free end across the index after extraction. Keep the
        # loaded skin pinned where the thumb already conforms to the post.
        seated = skin.copy()
        coxswain.oppose(skin, rays)
        pin = 1.-smooth((gauge(*seated.T)-.6)/5.)
        skin += pin[:, None]*(seated-skin)
    parts = [(skin, faces, colour)]
    # Follow the ulnar and radial gather applied by closing.detail.
    rays[0, 2:, 1] += 1.8
    rays[3, 2:, 1] -= 2.2
    for i in range(5):
        parts.append(nail(skin, faces, rays[i], i, beat, gauge, colour))
    offsets = np.cumsum([0]+[len(p) for p, _, _ in parts[:-1]])
    p = np.vstack([v for v, _, _ in parts])
    f = np.vstack([t+k for k, (_, t, _) in zip(offsets, parts)])
    colours = np.vstack([c for _, _, c in parts])
    tags = np.zeros((len(p), 2))
    tags[:, 0] = np.where(np.arange(len(p))<len(skin), 5., 6.)
    n = scull.fairing(p, f)
    ids, triangles, uv = charts(p, f, parts)
    lib.add(f'SM_BearHand{beat}', 'M_Stride', p[ids]*.001, triangles,
            n=n[ids], uv=uv, uv1=tags[ids], c=colours[ids], nanite=False, collision=False)


def build(lib):
    for beat in range(1, 5):
        make(lib, beat)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: bearhand.py OUTPUT')
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
