"""Glass Row | Tavi, who carries water between the counters.

Offline: python -IB porter.py INPUT NEW_OUTPUT. Uses only the MPFB graphical
data pinned by worker_sources.json (MakeHuman Team, CC0 1.0; see tailor.py).
The body keeps Neri's joints exactly: the walk and the two-post grip were
fitted to them. The skull, hair, colouring and clothes are Tavi's own.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tailor
import tailor_mesh as mesh
import tailor_paint as paint
import tailor_portrait as portrait
import tailor_work as work
from tailor import ramp
from tailor_mesh import grid, loop, unit
from tailor_portrait import cast, g

LINEN = np.array([158, 134, 96.])
DARK = np.array([54, 62, 70.])
# Linear gains onto one deep brown. The face is painted in its chart; ears, neck
# and hands carry their colour on the vertex. Both have to land on the same tone.
SKIN = np.array([.71, 1.03, 1.08])
REST = np.array([.690, .958, 1.093])
WOOL = np.array([96, 52, 38.])


class Bearer(tailor.Pattern):
    def __init__(self, files):
        super().__init__(files, True)
        self.name = 'Tavi'
        self.rng = np.random.default_rng(52291)
        ids = np.concatenate([np.arange(i, j+1) for i, j in self.groups['joint-r-eye']])
        home = self.v[ids].mean(0)
        z = self.v[:, 2]
        # Ease the new skull into the old neck; never touch arms or hands.
        head = ramp(home[2]-.215, home[2]-.135, z)*(abs(self.v[:, 1]) < .16)
        for key, amount in (('african-male', .46), ('caucasian-male', .14), ('asian-female', -.20), ('caucasian-female', -.10)):
            d = np.loadtxt(files[key+'-old.target.gz'])
            i = d[:, 0].astype(int)
            self.v[i] += head[i, None]*d[:, [3, 1, 2]]*[.0985, -.0984, .1015]*amount
        now = self.v[ids].mean(0)
        moved = (self.v-[now[0], 0, now[2]])*[1.015, 1.02, 1.025]+[home[0], 0, home[2]]
        self.v += head[:, None]*(moved-self.v)
        self.eye = self.v[ids].mean(0)
        self.h = self.v[:13380, 2].max()
        for side, sign in (('l', -1), ('r', 1)):
            eye = self.eye*[1, sign, 1]-[0, 0, .00045]
            self.J['eye_'+side] = eye
            self.J['brow_'+side] = eye+[-.018, 0, .018]
            for lid in ('upper', 'lower'):
                self.J['lid_'+lid+'_'+side] = eye-[.001, 0, .00095]


def recolour(a, first, last, tone, blue=False):
    """Redye cloth only. Keep the fold shading that is already in it."""
    for i in range(first, last):
        p, t, w, c, s, r, uv = a.pieces[i]
        if s[0] != 2:
            continue
        c = np.array(c, float)
        lum = c@[.3, .59, .11]
        use = c[:, 2] > c[:, 0] if blue else np.ones(len(c), bool)
        c = np.where(use[:, None], tone*(lum/78.)[:, None], c)
        a.pieces[i] = p, t, w, c, s, r, uv


def settle(a, legs):
    """Tuck the trousers under the belt and take the puff out of the sleeves."""
    names = {k: i for i, k in enumerate(a.names)}
    for i, (p, t, w, c, s, r, uv) in enumerate(a.pieces):
        p = p.copy()
        if i < legs:
            z = p[:, 2]
            front, back = [a.fit(z, np.full(len(z), q))[:, 0] for q in (0., np.pi)]
            side = a.fit(z, np.full(len(z), np.pi/2))[:, 1]
            mid, deep = .5*(front+back), .5*(front-back)
            far = np.hypot((p[:, 0]-mid)/deep, p[:, 1]/side)
            pull = np.where(far > .86, .86/np.maximum(far, 1e-6), 1.)
            k = ramp(a.waist-.27, a.waist-.17, z)
            pull = 1+(pull-1)*k
            p[:, 0] = mid+(p[:, 0]-mid)*pull
            p[:, 1] *= pull
        elif s[0] == 2:
            total = np.maximum(w.sum(1), 1e-9)
            for side in ('l', 'r'):
                S, E = a.J['upperarm_'+side], a.J['lowerarm_'+side]
                axis = unit(E-S)
                along = (p-S)@axis
                off = p-S-along[:, None]*axis
                use = w[:, names['upperarm_'+side]]/total*ramp(.21, .07, along)
                p -= off*(.36*use)[:, None]
                # A dropped shoulder: the cap lies down on the joint.
                top = S[2]+.040
                here = g(abs(p[:, 1]), abs(S[1]), .075)*(p[:, 1]*S[1] > 0)*(p[:, 2] > top)
                # Cloth over the joint only: the cap is above it as well.
                here = here*(1-ramp(.02, .30, w[:, [names['head'], names['neck_01']]].sum(1)/total))
                p[:, 2] -= .55*here*(p[:, 2]-top)
        a.pieces[i] = p, t, w, c, s, r, uv


def groom(a, v, t):
    """Close-cropped hair under a knitted cap turned up once at the edge."""
    origin = np.array([.009, 0, a.eye[2]+.024])
    s = loop(120)[None, :]
    low = np.interp(abs(s), [0, .40, .80, 1.05, 1.24, 1.42, 1.62, 1.9, 2.2, 2.6, np.pi],
                    [.44, .41, .24, -.10, -.34, -.38, -.10, -.18, -.48, -.80, -.88])
    u = np.linspace(0, 1, 22)[:, None]
    h = low+(np.pi/2-.03-low)*u

    def rays(angle):
        return np.stack(np.broadcast_arrays(np.cos(angle)*np.cos(s), np.cos(angle)*np.sin(s), np.sin(angle)), -1)
    ray = rays(h)
    r = cast(v, t, ray, origin)
    if r.max() > .18:
        raise ValueError('open scalp')
    # The cut fades into the skin: no step at the edge, skin tone at the root.
    lift = .0003+.0022*ramp(0, .20, u)+a.rng.normal(0, .00025, r.shape)*ramp(.05, .2, u)
    root = ramp(.13, 0, u)[..., None]
    grey = g(abs(s), 1.35, .4)[..., None]
    tone = [44, 34, 30]+grey*[44, 42, 40]+a.rng.normal(0, 7, (*r.shape, 1))
    hair = origin+ray*(r+lift)[..., None]
    hair[:, -1], tone[:, -1] = hair[:, 0], tone[:, 0]
    grid(a, hair, 'head', tone*(1-root)+np.array([125, 82, 60])*root, 1, .74, 'hair')
    # Cap edge sits above the brow and ears and lower on the nape.
    edge = .50+.03*np.cos(s)-.46*ramp(.5, 2.6, abs(s))+.012*np.sin(2*s+.5)
    w = np.linspace(0, 1, 26)[:, None]
    angle = edge+(np.pi/2-.012-edge)*w
    d = rays(angle)
    skull = cast(v, t, d, origin)
    from scipy.ndimage import gaussian_filter, maximum_filter
    skull = np.maximum(gaussian_filter(maximum_filter(skull, size=(3, 5), mode=('nearest', 'wrap')), (1.2, 2.2), mode=('nearest', 'wrap')), skull)
    rib = np.cos(60*s)
    slack = .010*g(w, .62, .30)*(1+.35*np.sin(2*s+1.1))+.0025*np.sin(3*s+9*w)*w*(1-w)*4
    shell = origin+d*(skull+.0046+slack+.0007*rib*(1-w)**.5)[..., None]
    shell[:, -1] = shell[:, 0]
    grid(a, shell, 'head', WOOL+(rib*(1-w))[..., None]*9, 2, .90, 'cloth')
    top = shell[-1].mean(0)+[0, 0, .001]
    grid(a, np.stack([shell[-1], np.broadcast_to(top, shell[-1].shape)]), 'head', WOOL, 2, .90, 'cloth')
    # The turn-up: out of the hair, under the edge, up, and back in to the cap.
    q = np.array([-.020, -.058, -.075, -.055, .02, .11, .185, .205, .19])[:, None]
    out = np.array([-.0085, -.0030, .0046, .0092, .0112, .0112, .0094, .0062, .0030])[:, None]
    d = rays(edge+q)
    rim = np.maximum(cast(v, t, d, origin), 0)
    rim = np.maximum(gaussian_filter(maximum_filter(rim, size=(3, 3), mode=('nearest', 'wrap')), (.8, 2.2), mode=('nearest', 'wrap')), rim)
    roll = origin+d*(rim+.0034+.68*out+.0009*rib)[..., None]
    roll[:, -1] = roll[:, 0]
    grid(a, roll, 'head', WOOL*.86+(rib*np.ones_like(q))[..., None]*11, 2, .92, 'cloth')


def fit(root):
    a = Bearer(tailor.load(Path(root)))
    work.trousers(a)
    legs = len(a.pieces)
    kept = work.carrier
    work.carrier = lambda _: None      # no freight strap: the load is in the hands
    try:
        work.body(a)
    finally:
        work.carrier = kept
    recolour(a, 0, legs, DARK)
    recolour(a, legs, len(a.pieces), LINEN, True)
    # The cropped groom, older skin layout and plain cloth are Senn's branch.
    a.neri = False
    first = len(a.pieces)
    portrait.hands(a)
    kept = portrait.hair
    portrait.hair = groom
    try:
        portrait.portrait(a)
    finally:
        portrait.hair = kept
    for i in range(first, len(a.pieces)):
        p, t, w, c, s, r, uv = a.pieces[i]
        if s[0] == 0:
            c = np.array(c, float)
            # The mouth is only a little redder than the cheek beside it.
            # Only the painted front chart; the other charts carry the skin itself.
            face = (uv*2048 < 1012).all(1)
            c = np.where(face[:, None], 255-(255-c)*.45, encode(mesh.swatch(c)*REST))
            a.pieces[i] = p, t, w, c, s, r, uv
    settle(a, legs)
    return a


def encode(c):
    """Linear to 0-255 display values."""
    return 255*np.where(c <= .0031308, 12.92*c, 1.055*np.maximum(c, 1e-9)**(1/2.4)-.055)


def tone(path):
    """Set the reflectance of the skin chart alone, in linear light."""
    with Image.open(path) as im:
        tex = np.asarray(im).copy()
    left, top, w, h = mesh.TILES['skin']
    area = np.s_[top-16:top+h+16, left-16:left+w+16]
    c = mesh.swatch(tex[area].astype(float))*SKIN
    tex[area] = np.clip(encode(c)+.5, 0, 255).astype('u1')
    # Older eyes: the whites are warm and never the brightest thing in a dim room.
    left, top, w, h = mesh.TILES['eye']
    area = np.s_[top-16:top+h+16, left-16:left+w+16]
    y, x = np.mgrid[:h+32, :w+32]
    white = ramp(5.9, 6.6, np.hypot(x-256, y-256)*.075)[..., None]
    tex[area] = np.clip(tex[area]*(1-white*(1-np.array([.80, .765, .71])))+.5, 0, 255).astype('u1')
    Image.fromarray(tex).save(path, compress_level=6)


def dress(root, out):
    a = fit(root)
    mesh.save(a, Path(out))
    paint.atlas(a, Path(out))
    tone(Path(out)/'T_Tavi.png')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: porter.py INPUT NEW_OUTPUT')
    target = Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=False)
    dress(Path(sys.argv[1]), target)
