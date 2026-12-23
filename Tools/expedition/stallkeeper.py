"""Glass Row | Suri, who keeps the fruit counter.

Offline: python -IB stallkeeper.py INPUT NEW_OUTPUT. Uses only the MPFB graphical
data pinned by worker_sources.json (MakeHuman Team, CC0 1.0; see tailor.py).
She shares Iri's joint layout, so one arm solver serves both counters, but is
shorter and broader, with her own skull, hair, colouring and clothes.
"""
from pathlib import Path
import sys

import numpy as np
from numpy import cos, pi, sin
from PIL import Image, PngImagePlugin
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tailor
import tailor_mesh as mesh
from tailor_mesh import TILES, add, asuv, grid, loop, path, sphere, thread, unit
from tailor_paint import layers
from tailor_portrait import cast, g
from tailor_work import blouse, fade, hem, mix, xyz
from baker import Baker, palms

STATURE = .952
HEAD = 1.055
UPPER, LOWER = 2.2, .7
SKIN = np.array([.76, .765, .775])
SHELL = np.array([58, 104, 101.])
TRIM = np.array([206, 158, 74.])


class Keeper(Baker):
    def __init__(self, files):
        super().__init__(files)
        self.name = 'Suri'
        self.rng = np.random.default_rng(30719)
        head = (self.v[:, 2] > self.eye[2]-.30) & (abs(self.v[:, 1]) < .20)
        for key, amount in (('african', .52), ('asian', .20), ('caucasian', -.17)):
            d = np.loadtxt(files[key+'-female-old.target.gz'])
            i = d[:, 0].astype(int)
            self.v[i] += head[i, None]*d[:, [3, 1, 2]]*[.0985, -.0984, .1015]*amount
        ids = np.concatenate([np.arange(i, j+1) for i, j in self.groups['joint-r-eye']])
        ex, _, ez = self.v[ids].mean(0)
        self.v[head] = (self.v[head]-[ex, 0, ez])*[1.0, .985, 1.018]+[.083, 0, 1.55]
        x, y, z = self.v.T
        h, d = 1000*(z-1.55), 1000*abs(y)
        m = .001*head*fade(x, .032, .086)
        # Broad low bridge and wings, long upper lip, square chin; deep-set lids.
        y += np.sign(y)*m*(3.1*g(d, 13, 8)*g(h, -40, 9)+3.6*g(d, 46, 16)*g(h, -84, 22))
        x += m*(-1.8*g(h, -20, 13)*g(d, 0, 8)+2.3*g(h, -68, 9)*g(d, 0, 22)
                + 2.2*g(h, 17, 8)*g(d, 32, 20)+2.4*g(h, -97, 11)*g(d, 0, 20))
        # The deep-set lids had closed to five millimetres and hid the iris.
        # Eight is an old woman's eye, and a blink still meets.
        ex, ey, ez = self.v[ids].mean(0)
        across = 1000*(abs(self.v[:, 1])-ey)
        up = 1000*(self.v[:, 2]-ez)
        front = head*fade(self.v[:, 0], ex+.006, ex+.012)
        self.v[:, 2] += .001*front*g(across, 0, 11)*(UPPER*g(up, 3.4, 4.2)-LOWER*g(up, -4.6, 3.4))
        self.eye = self.v[ids].mean(0)
        self.h = self.v[head, 2].max()
        for side, sign in (('l', -1), ('r', 1)):
            eye = self.eye*[1, sign, 1]-[.00022, 0, .00062]
            self.J['eye_'+side] = eye
            self.J['brow_'+side] = eye+[-.018, 0, .017]
            for lid in ('upper', 'lower'):
                self.J['lid_'+lid+'_'+side] = eye-[.001, 0, .0009]


def pareo(a, front, fw, back, bw):
    """A printed cloth wound once and a half about the hips, tucked at her left."""
    rows = np.arange(4, 23)
    ring = np.concatenate([front[rows], back[rows][:, -2::-1]], 1).copy()
    w = np.concatenate([fw[rows], bw[rows][:, -2::-1]], 1)
    s = np.linspace(0, 2*pi, ring.shape[1])[None, :]
    v = np.linspace(0, 1, len(rows))[:, None]
    centre = np.array([-.026, 0])
    out = unit(ring[..., :2]-centre)
    low = 1-v
    lift = .0085+.006*low+low*(.0045*sin(13*s+3*v)+.0028*sin(23*s-5*v))+.0022*sin(31*s+17*v)*v
    ring[..., :2] += out*lift[..., None]
    ring[..., 2] += .006*sin(3*s+.7)*low
    ring[:, -1], w[:, -1] = ring[:, 0], w[:, 0]
    arc = np.r_[0, np.linalg.norm(np.diff(ring[9], axis=0), axis=1).cumsum()]
    # Two half turns of the chart, cut at the seam rather than mirrored.
    n = ring.shape[1]//2
    for part in (slice(0, n+1), slice(n, None)):
        t = arc[part][None, :]
        t = (t-t[0, 0])/(t[0, -1]-t[0, 0])
        grid(a, ring[:, part], w[:, part], [255]*3, 2, .8, None, uv=asuv('wax', t, 1-v))
    inside = ring[:4].copy()
    inside[..., :2] -= out[:4]*.004
    grid(a, inside, w[:4], [118, 78, 44], 2, .8, 'cloth', flip=True)
    grid(a, np.stack((inside[0], ring[0])), w[0], TRIM*.8, 2, .8, 'cloth')
    hem(a, ring[0], w[0], TRIM*.82, .0022, n=5)
    # The free edge hangs in front of the left thigh and shows its thickness.
    j = np.interp(np.arange(len(rows)), [0, 18], [8, 11.5])
    k = j.astype(int)
    f = (j-k)[:, None]
    i = np.arange(len(rows))
    edge = ring[i, k]*(1-f)+ring[i, k+1]*f+np.c_[out[i, k]*.004, np.zeros(len(rows))]
    hem(a, edge, w[i, k], TRIM, .003, False, 5)
    # Rolled waist and the tuck that holds it.
    band = np.concatenate([front[20:25], back[20:25, -2::-1]], 1).copy()
    bw2 = np.concatenate([fw[20:25], bw[20:25, -2::-1]], 1)
    o = unit(band[..., :2]-centre)
    r = np.array([.0165, .0225, .0245, .021, .011])[:, None]+.0018*sin(19*s+2)
    band[..., :2] += o*r[..., None]
    band[..., 2] += .004*sin(2*s+.4)
    band[:, -1], bw2[:, -1] = band[:, 0], bw2[:, 0]
    grid(a, band, bw2, [171, 118, 62], 2, .78, 'cloth')
    for q in (1, 3):
        hem(a, band[q], bw2[q], [130, 84, 45], .0014, n=4)
    at = band[2, 9]
    sphere(a, at+[.004, 0, .002], [.016, .026, .019], bw2[2, 9], [176, 123, 66], 2, .78, 16, 9)


def groom(a, v, t):
    """Hair drawn back in combed rows to a coil, a worn band across the crown."""
    origin = np.array([.009, 0, a.eye[2]+.025])
    n = 112
    s = loop(n)[None, :]
    low = np.interp(abs(s), [0, .32, .66, .95, 1.16, 1.36, 1.6, 1.95, 2.25, 2.65, pi],
                    [.53, .51, .41, .17, -.20, -.30, -.13, -.27, -.62, -.82, -.86])
    low += .012*sin(9*s+.6)+.007*sin(17*s)
    u = np.linspace(0, 1, 30)[:, None]
    angle = low+(pi/2-.02-low)*u
    ray = xyz(cos(angle)*cos(s), cos(angle)*sin(s), sin(angle))
    r = cast(v, t, ray, origin)
    if r.max() > .175:
        raise ValueError('missed scalp')
    r = np.maximum(gaussian_filter1d(r, 1.4, axis=1, mode='wrap'), r)
    # The comb lines run from the brow over to the coil behind.
    p0 = ray*r[..., None]
    comb = 420*p0[..., 1]+60*sin(9*p0[..., 1])*p0[..., 0]
    ridge = .0011*cos(comb)+.0005*cos(2.3*comb+1.1)
    lift = .0008+fade(u, 0, .16)*(.0062+ridge)
    hair = origin+ray*(r+lift)[..., None]
    hair[:, -1] = hair[:, 0]
    temple = g(abs(s), 1.05, .5)*(1-u)**.6
    streak = np.clip(sin(comb*.5+2.1)-.55, 0, 1)
    tone = [43, 33, 29]+ridge[..., None]*7000+((.75*temple+.42*streak))[..., None]*[92, 88, 82]
    root = fade(u, .11, 0)[..., None]
    tone = tone*(1-.72*root)+np.array([92, 60, 47])*.72*root
    grid(a, hair, 'head', tone, 1, .60, 'hair')
    grid(a, np.stack([hair[0]-.003*ray[0], hair[0]]), 'head', tone[0], 1, .66, 'hair')
    cap = hair[-1].mean(0)
    grid(a, np.stack([hair[-1], np.broadcast_to(cap+[0, 0, .0006], hair[-1].shape)]), 'head', tone[-1], 1, .62, 'hair')
    # Short hairs that never reach the band soften the cut line.
    for j in range(520):
        q = a.rng.uniform(0, n)
        i = int(q) % n
        root = hair[1, i]*(1-q % 1)+hair[1, i+1]*(q % 1)
        back = unit(hair[4, i]-hair[0, i])
        side = unit(np.cross(back, ray[0, i]))
        L = a.rng.uniform(.006, .017)
        f = np.linspace(0, 1, 5)[:, None]
        sway = a.rng.uniform(-.35, .35)
        line = root-back*.006+f*L*(back+sway*side*f)+ray[0, i]*(.0012*sin(pi*f)-.0006)
        grey = a.rng.random() < .10+.3*g(abs(s[0, i]), 1.05, .4)
        thread(a, line, .00021*np.array([1, 1.1, .9, .6, .15]), 'head', [104, 94, 84] if grey else [41, 30, 26], 1, .6, 3)
    # Coil: the drawn hair turned on itself, wound from the scalp outwards.
    tie = origin+np.array([-.094, 0, .012])
    sphere(a, tie, [.036, .038, .038], 'head', [38, 28, 25], 1, .66, 22, 12)
    m = 190
    f = np.linspace(0, 1, m)
    turn = 2*pi*3.7*f+.8
    rad = .0405*cos(.5*pi*.95*f**1.15)
    centre = tie+np.stack([.012-.050*sin(.5*pi*f**.95), rad*cos(turn), rad*sin(turn)], 1)
    d = unit(np.gradient(centre, axis=0))
    e = unit(np.cross(d, unit(centre-tie)))
    for strand in range(3):
        ph = turn*4.2+strand*2*pi/3
        line = centre+.0047*(cos(ph)[:, None]*e+sin(ph)[:, None]*np.cross(d, e))
        shade = np.array([50, 38, 33]) if strand else np.array([84, 75, 68])
        thread(a, line, .0072*fade(f, -.03, .03)*fade(f, 1.02, .95), 'head', shade, 1, .6, 7, tile='hair')
    # A folded strip of cloth over the crown, down behind the ears and under
    # the coil. Lay it on the combed hair itself, not on the scalp below.
    count = hair.shape[0]*hair.shape[1]
    idx = np.arange(count).reshape(hair.shape[:2])
    faces = mesh.tri(np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], 2).reshape(-1, 4))
    ang = np.linspace(-pi, pi, 121)[None, :]
    wide = np.linspace(-1, 1, 7)[:, None]
    C, S = cos(ang), sin(ang)
    over = fade(C, -.18, .22)
    spine = xyz(C*(1-over+over*cos(1.05)), S, C*(.40*(1-over)+over*sin(1.05)))
    across = xyz(-over*sin(1.05), 0*S, (1-over)+over*cos(1.05))
    dirs = unit(spine+(.125*wide)[..., None]*across)
    skull = cast(v, t, dirs, origin)
    skull[skull > .175] = 0
    fur = cast(hair.reshape(-1, 3), faces, dirs, origin)
    fur[fur > .175] = 0
    rr = np.maximum(skull, fur)
    from scipy.ndimage import maximum_filter
    rr = np.maximum(gaussian_filter1d(maximum_filter(rr, size=(3, 3), mode=('nearest', 'wrap')), 2, axis=1, mode='wrap'), rr)
    crease = .0010*sin(3.2*wide+2*sin(3*ang))
    strip = origin+dirs*(rr+.0016+.0020*(1-wide**4)+crease)[..., None]
    strip[:, -1] = strip[:, 0]
    grid(a, strip, 'head', TRIM+crease[..., None]*9000, 2, .76, 'cloth', flip=True)
    grid(a, strip, 'head', TRIM*.6, 2, .8, 'cloth')
    for q in (0, -1):
        hem(a, strip[q], a.one('head'), TRIM*.72, .0014, n=5)


def crease(x):
    """A cloth fold: a narrow ridge with a wide, shallow valley."""
    return np.exp(1.9*(cos(x)-1))-.33


def drape(a):
    """Let the blouse hang. One smooth field moves cloth, piping and buttons."""
    names = {k: i for i, k in enumerate(a.names)}
    trunk = [names[k] for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03')]
    for i, (p, t, w, c, s, r, uv) in enumerate(a.pieces):
        if s[0] == 0 or s[0] == 1 or s[0] == 5:
            continue
        p = p.copy()
        total = np.maximum(w.sum(1), 1e-9)
        x, y, z = p.T
        th = np.arctan2(y, x+.026)
        body = w[:, trunk].sum(1)/total*fade(z, 1.035, 1.075)*fade(z, 1.40, 1.31)
        # Gathers rise out of the sash and die at the bust.
        low = fade(z, 1.24, 1.07)
        d = .0062*low*crease(15*th+2.2*sin(2*th+1)+9*(z-1.05))
        # Cloth bags over the sash, more in front than behind.
        d += .013*g(z, 1.085, .034)*(.7+.3*cos(th))
        # Drag lines run from each underarm down towards the closure.
        for sign in (-1, 1):
            near = g(sign*th, .95, .62)*g(z, 1.235, .085)
            d += .0068*near*crease(74*(z-1.23)+4.6*(sign*th-.9))
        # Take some air out of the chest before the folds go in.
        d -= .010*g(z, 1.25, .08)*(.6+.4*cos(th))
        out = np.stack([cos(th), sin(th), 0*th], 1)
        p += out*(d*body)[:, None]
        p[:, 2] -= .007*g(z, 1.075, .03)*body
        for side, sign in (('l', -1), ('r', 1)):
            S, E, W = [a.J[k+'_'+side] for k in ('upperarm', 'lowerarm', 'hand')]
            L = np.linalg.norm(E-S)
            for at, axis, use in ((S, unit(E-S), names['upperarm_'+side]), (E, unit(W-E), names['lowerarm_'+side])):
                q = p-at
                along = q@axis
                off = q-along[:, None]*axis
                far = np.linalg.norm(off, axis=1)
                e1 = unit(np.cross(axis, [0, 0, 1.]))
                e2 = np.cross(axis, e1)
                ph = np.arctan2(off@e2, off@e1)
                k = w[:, use]/total*(s == 2)*fade(far, .015, .035)
                if use == names['upperarm_'+side]:
                    fold = .0062*fade(along, .02, .08)*fade(along, L, L-.07)*crease(5*ph+15*along+1.7*sin(2*ph))
                    fold += .0050*g(along, L-.02, .05)*crease(95*along+1.8*cos(ph))
                    # Weight pulls the slack to the underside.
                    fold += .008*g(along, .62*L, .07)*np.clip(-off[:, 2]/np.maximum(far, 1e-6), 0, 1)
                else:
                    fold = .0042*g(along, .055, .05)*crease(88*along+1.5*cos(ph)+.8)
                p += off/np.maximum(far, 1e-6)[:, None]*(fold*k)[:, None]
        a.pieces[i] = p, t, w, c, s, r, uv


def weigh(a):
    """Settle the finished clothes on a fuller figure, then set her height."""
    names = {k: i for i, k in enumerate(a.names)}
    pivot = a.J['head'].copy()
    core = [names[k] for k in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r')]
    for i, (p, t, w, c, s, r, uv) in enumerate(a.pieces):
        total = np.maximum(w.sum(1), 1e-9)
        k = w[:, core].sum(1)/total*fade(p[:, 2], .50, .80)*fade(p[:, 2], 1.40, 1.22)
        p = p.copy()
        belly = g(p[:, 2], 1.02, .12)*fade(p[:, 0], -.02, .10)
        p[:, 0] = -.026+(p[:, 0]+.026)*(1+.085*k)+.014*belly*k
        p[:, 1] *= 1+.082*k
        # Set the sleeve closer to the arm; the cap was cut for Iri's coat.
        for side in ('l', 'r'):
            S, E = a.J['upperarm_'+side], a.J['lowerarm_'+side]
            axis = unit(E-S)
            along = (p-S)@axis
            off = p-S-along[:, None]*axis
            # Down the whole arm, or the cap still stands out like a pad.
            use = w[:, names['upperarm_'+side]]/total*(s == 2)
            p -= off*((.27*fade(along, .20, .08)+.17*fade(along, .27, .17)*fade(along, -.06, .03))*use)[:, None]
            # A sleeve narrows to the elbow. This one widened, and with the
            # rolled cuff it read as a balloon on either side of the joint.
            W = a.J['hand_'+side]
            fore = unit(W-E)
            low = np.maximum(0, (p-E)@fore)
            near = p-S-np.clip((p-S)@axis, 0, np.linalg.norm(E-S))[:, None]*axis
            over = p-E-low[:, None]*fore
            past = fade(along, np.linalg.norm(E-S)-.045, np.linalg.norm(E-S)+.045)
            spoke = near*(1-past)[:, None]+over*past[:, None]
            arm = w[:, [names['upperarm_'+side], names['lowerarm_'+side]]].sum(1)/total*(s == 2)
            p -= spoke*(.21*fade(along, .10, .22)*fade(low, .30, .16)*arm)[:, None]
            # The yoke stood proud of the shoulder. Let it lie down.
            near = g(np.linalg.norm(p-S-.03*axis, axis=1), 0, .075)*(s == 2)
            p[:, 2] -= .017*near*fade(p[:, 2], S[2]+.005, S[2]+.050)
            # From the neck the line only falls. The cap used to climb again
            # over the joint and sat there like a ball.
            side_y = np.sign(S[1])*p[:, 1]*STATURE
            press = np.interp(side_y, [.120, .135, .150, .165, .180, .195, .210, .225, .240],
                              [1., .80, .66, .54, .48, .52, .66, .85, 1.])
            rise = np.maximum(0, p[:, 2]-S[2]+.021)
            p[:, 2] -= rise*(1-press)*(s == 2)*fade(p[:, 0], -.17, -.13)
        # Her neck fills the collar behind as well as in front.
        back = (s == 2)*fade(p[:, 2], 1.375, 1.41)*fade(p[:, 2], 1.47, 1.455)*fade(p[:, 0], -.035, -.075)*(abs(p[:, 1]) < .10)
        p[:, 0] += .024*back
        up = w[:, [names[q] for q in a.names if q == 'head' or q[:3] in ('lid', 'bro', 'eye')]].sum(1)/total
        p += ((p-pivot)*(HEAD-1))*up[:, None]
        a.pieces[i] = p*STATURE, t, w, c, s, r, uv
    for k in a.J:
        if k[:3] in ('lid', 'bro', 'eye'):
            a.J[k] = pivot+(a.J[k]-pivot)*HEAD
        a.J[k] = a.J[k]*STATURE


def tint(a):
    left, top, width, _ = TILES['skin']
    for i, (p, t, w, c, s, r, uv) in enumerate(a.pieces):
        c = np.array(c, float)
        if s[0] == 0:
            px = uv*2048
            chart = (px[:, 0] < left+width+8) & (px[:, 1] < top+width+8)
            c = np.where(chart[:, None], c, c*SKIN)
        elif s[0] == 2:
            red = c[:, 0] > 1.85*np.maximum(c[:, 1], 1)
            lum = c@[.3, .59, .11]
            c = np.where(red[:, None], SHELL*(lum/82.)[:, None], c)
        a.pieces[i] = p, t, w, c, s, r, uv


def fit(root):
    import baker_clothes as cloth
    import baker_face as face
    a = Keeper(tailor.load(Path(root)))
    kept = cloth.apron, face.crop
    cloth.apron, face.crop = pareo, groom
    try:
        cloth.shoes(a)
        cloth.trousers(a)
        cloth.coat(a)
        cloth.sleeves(a, mitt=False)
        palms(a)
        face.portrait(a)
    finally:
        cloth.apron, face.crop = kept
    tint(a)
    drape(a)
    weigh(a)
    return a


def printed(rng, n):
    """Two-block print: leaf sprays in reserve on rust, a comb border at the hem."""
    y, x = np.mgrid[:n, :n].astype('f')
    cloud, fleck, grain = [layers(rng, n, k) for k in (47, 5, 1)]
    weave = 5*sin(x*2.15+.09*cloud)*cos(y*2.38)+4*sin((x+y)*1.69)
    c = np.array([151, 79, 41], 'f')+(4*cloud+3*fleck+4*grain+weave)[..., None]
    x, y = x-16, y-16
    n -= 32
    pitch = n/6
    row = np.floor(y/pitch)
    u = (x+row*pitch*.5+1.6*fleck) % pitch-pitch/2
    v = y % pitch-pitch/2+1.2*cloud
    leaf = np.zeros_like(x)
    for q in range(5):
        th = -1.25+q*.62
        du, dv = u*np.cos(th)+(v-26)*np.sin(th), (v-26)*np.cos(th)-u*np.sin(th)
        body = fade((dv+36)**2/30**2+(du/(8.2*(1+.004*dv)))**2, 1.05, .93)
        vein = g(du, 0, 1.2)*fade(dv, -8, -14)
        leaf = np.maximum(leaf, body*(1-.75*vein))
    c += leaf[..., None]*(np.array([222, 190, 134])-c)*(.90+.05*fleck.clip(-2, 2))[..., None]
    dot = fade(np.hypot((u+pitch/2) % pitch-pitch/2, v), 8, 6.4)*(abs(u) > pitch*.3)
    c += dot[..., None]*(np.array([45, 78, 82])-c)*.9
    edge = y > .86*n
    comb = (abs((x+.5*fleck) % (n/29)-n/58) < 8) & (y > .885*n) & (y < .955*n)
    c = np.where(edge[..., None], np.array([45, 78, 82])+(4*cloud+4*grain+weave)[..., None], c)
    c = np.where((edge & comb)[..., None], np.array([214, 178, 116])+(4*grain+weave)[..., None], c)
    # Years of hands and washing: paler where it folds at the hip.
    c += (g(y, .12*n, .1*n)*(8+4*cloud))[..., None]
    return c


def atlas(a, out):
    import tempfile
    import baker_dye
    with tempfile.TemporaryDirectory() as d:
        baker_dye.atlas(a, Path(d))
        with Image.open(Path(d)/'T_Iri.png') as im:
            tex = np.asarray(im).astype('f')
    rng = np.random.default_rng(71106)
    left, top, w, _ = TILES['skin']
    area = np.s_[top-16:top+w+16, left-16:left+w+16]
    n = w+32
    skin = tex[area]
    blur = np.array([154, 94, 67], 'f')
    # Keep the painted structure, quieten Iri's freckles, then deepen.
    skin = blur+(skin-blur)*np.where(skin < blur, .72, .95)
    mottled = 2.2*layers(rng, n, 33)+1.4*layers(rng, n, 8)
    tex[area] = skin*SKIN+mottled[..., None]*[1, .72, .6]
    left, top, w, _ = TILES['eye']
    area = np.s_[top-16:top+w+16, left-16:left+w+16]
    y, x = np.mgrid[:w+32, :w+32].astype('f')
    r = np.hypot(x-256, y-256)*.075
    dark = fade(r, 6.0, 5.6)[..., None]
    tex[area] *= 1-dark*(1-np.array([.60, .56, .60]))
    white = (1-dark)*fade(r, 14, 9)[..., None]
    # Lids shade the ball from above and at both corners. The iris ends in a
    # dark ring, which is what is left of an eye across a counter.
    shade = 1-.34*fade(y-256, 10, -70)-.22*fade(abs(x-256), 85, 165)
    tex[area] += (np.array([178, 163, 149])*shade[..., None]-tex[area])*.84*white
    tex[area] *= 1-.55*np.exp(-((r-5.5)/.62)**2)[..., None]
    left, top, w, _ = TILES['wax']
    tex[top-16:top+w+16, left-16:left+w+16] = printed(rng, w+32)
    meta = PngImagePlugin.PngInfo()
    meta.add(b'sRGB', b'\x00')
    Image.fromarray(np.clip(tex, 0, 255).astype('u1')).save(out/'T_Suri.png', pnginfo=meta, compress_level=6)


def dress(root, out):
    a = fit(root)
    mesh.save(a, Path(out))
    atlas(a, Path(out))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: stallkeeper.py INPUT NEW_OUTPUT')
    target = Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=False)
    dress(Path(sys.argv[1]), target)
