"""Pick marks on a dressed face, as one tiling map.

Glass Row's blocks carried only a scan of cut stone. Its grain is under a
millimetre, which nobody sees from the footway, and long soft ripples stood in
for the tooling: up close the wall passed for plaster or hide. A mason's point
leaves separate strokes, as long as a finger joint or two, sharp where it went
in and shallow where it slid out, in rough rows across the blow. Drawn at half
this size they passed for sleet.

Red and green are the slope along and across the blow, blue how deep, alpha the
pale crystals and the bruise a blow leaves. row_stone.hlsl turns it per course.
"""
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

# Metres the map covers, texels, and the steepest slope it stores.
SPAN, TEXELS, STEEP = 1.6, 2048, 1.1
ROW, STEP = .034, .062


def wrap(noise, metres):
    """Tiling noise with features of about this size, unit spread."""
    f = np.fft.fftfreq(TEXELS, SPAN/TEXELS)
    r = np.hypot(*np.meshgrid(f, f))*metres
    out = np.fft.ifft2(np.fft.fft2(noise)*np.exp(-.5*(r/.45)**2)*(r > 0)).real
    return out/out.std()


def dents(rng):
    """Depth in metres of every dent, the deepest winning where they meet."""
    cell = SPAN/TEXELS
    depth = np.zeros((TEXELS, TEXELS))
    bruise = np.zeros_like(depth)
    rows = round(SPAN/ROW)
    for i in range(rows):
        many = round(SPAN/STEP*rng.uniform(.82, 1.12))
        start = rng.uniform(0, STEP)
        for j in range(many):
            if rng.random() < .13:
                continue
            x = start+(j+rng.uniform(-.34, .34))*SPAN/many
            y = (i+rng.uniform(-.42, .42))*SPAN/rows
            long = rng.uniform(.022, .058)
            wide = rng.uniform(.0044, .0090)
            deep = rng.uniform(.0010, .0032)*(long/.040)**.4
            turn = rng.normal(0, .16)
            n = int(np.ceil((long+.008)/cell))
            u, v = np.meshgrid(np.arange(-n, n+1)*cell, np.arange(-n, n+1)*cell)
            c, s = np.cos(turn), np.sin(turn)
            a, b = (c*u+s*v)/long+.32, (-s*u+c*v)/wide
            # Drops in over a tenth of its length and slides out over the rest.
            b = b+.22*np.sin(5*a+rng.uniform(0, 6))
            fall = np.where(a < .10, a/.10, (1-a)/.90).clip(0, 1)
            dent = deep*np.minimum(1, 1.5*fall)*np.clip(1-np.abs(b)/np.sqrt(np.maximum(.10, fall)), 0, 1)**.85
            rim = np.exp(-((a-.02)/.16)**2-(b/.95)**2)
            iy = (int(y/cell)+np.arange(-n, n+1)) % TEXELS
            ix = (int(x/cell)+np.arange(-n, n+1)) % TEXELS
            at = np.ix_(iy, ix)
            depth[at] = np.maximum(depth[at], dent)
            bruise[at] = np.maximum(bruise[at], rim*rng.uniform(.3, 1))
    return depth, bruise


def scars(rng, many, tilt):
    """The slope of flat facets, each leaning its own way. Tiles.

    Given as slope, not height: planes laid at random do not meet, and the steps
    between them drew a web of cracks over the whole wall."""
    at = rng.uniform(0, SPAN, (many, 2))
    lean = rng.normal(0, tilt, (many, 2))
    shift = np.array([(i, j) for i in (-SPAN, 0, SPAN) for j in (-SPAN, 0, SPAN)])
    tree = cKDTree((at[None]+shift[:, None]).reshape(-1, 2))
    g = (np.arange(TEXELS)+.5)*SPAN/TEXELS
    q = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    # Wander a little, or the edges are ruled straight.
    q = q+.0016*np.stack((wrap(rng.normal(size=(TEXELS, TEXELS)), .012), wrap(rng.normal(size=(TEXELS, TEXELS)), .012)), -1).reshape(-1, 2)
    _, i = tree.query(q, workers=4)
    return lean[i % many].reshape(TEXELS, TEXELS, 2)


def pecked(seed=4127):
    rng = np.random.default_rng(seed)
    depth, bruise = dents(rng)
    noise = lambda: rng.normal(size=depth.shape)
    # The face between the dents broke away in small flat scars with sharp edges.
    lean = scars(rng, 900, .17)+scars(rng, 5200, .08)
    height = -depth+.00010*wrap(noise(), .0035)
    cell = SPAN/TEXELS
    along = (np.roll(height, -1, 1)-np.roll(height, 1, 1))/(2*cell)+lean[..., 0]
    across = (np.roll(height, -1, 0)-np.roll(height, 1, 0))/(2*cell)+lean[..., 1]
    # Feldspar shows as pale laths a few millimetres long, thinly scattered.
    lath = np.clip((np.maximum(wrap(noise(), .0042), wrap(noise(), .0060))-1.95)/.7, 0, 1)
    pale = np.clip(.20*lath+.45*bruise, 0, 1)
    out = np.dstack((.5+.5*along/STEEP, .5+.5*across/STEEP, depth/.0046, pale))
    return np.round(255*np.clip(out, 0, 1)).astype('uint8')


def build(lib):
    Image.fromarray(pecked()).save(lib.d/'T_Pecked.png', compress_level=3)
    lib.texture('T_Pecked', 'cascade')
