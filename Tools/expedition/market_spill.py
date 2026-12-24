"""Water standing in the joints of the market floor.

The flags are separate stones with an open joint between them, so a pool drawn
on their faces stops at every gap. Bake where the floor is low into one small
map. row_stone.hlsl reads its pools from it, and the joints glass_row.py lays
are closed from it at one level. A coarse level of a tiled texture will not do:
the engine sharpens those as it makes them, so no recipe can tell where the
pools will be. The strip wears the same stone, which makes it water by the same
rule. At the edge of a pool it sinks into the joint and is gone.
"""
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, zoom

import glass_row
from cistern import Yard

# Under the lowest arris (.3178) and over the shoulder of the joint.
LEVEL, SUNK, HALF = .3174, .0125, .0125
STEP = .015
# Across a joint, from the gap outwards: how much of the stone's own colour is
# seen through the water. Its shoulders lie a few millimetres under; the gap is
# as dark flooded as it is dry. One colour all the way over read as mortar.
ACROSS = ((.0037, .035), (.0046, .16), (.0074, .62), (.0104, .97), (HALF, 1.))
# The baked map: hall metres it covers, texels, and how low a flag must lie to
# hold water. Its grey is the distance to the waterline, half grey on the line,
# over REACH metres. Spilt water draws itself into a few round shapes with an
# edge millimetres wide. Cut straight from the noise it was twenty ragged
# pieces that faded out over a hand's breadth, which is a stain.
AT, SIZE, TEXELS, EDGE, REACH = (42., -14.5), (13., 4.7), (1024, 512), .6002, .24
ROUND, LEAST, BRINK, LAP = .060, .03, .004, .022


def _step(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def tap(t, u, v, c=0):
    h, w = t.shape[:2]
    return map_coordinates(t[..., c], [(v % 1)*h-.5, (u % 1)*w-.5], order=1, mode='grid-wrap')


def basin(patch):
    """Where the flags are worn low, as the grey map the game loads."""
    low = patch
    for _ in range(4):
        h, w = low.shape[:2]
        low = low.reshape(h//2, 2, w//2, 2, -1).mean((1, 3))
    x, y = np.meshgrid(AT[0]+SIZE[0]*(np.arange(TEXELS[0])+.5)/TEXELS[0], AT[1]+SIZE[1]*(np.arange(TEXELS[1])+.5)/TEXELS[1])
    lane = (1-_step(.55, 1.75, abs(y+12.15)))*_step(42.6, 44.2, x)*(1-_step(52.6, 54.4, x))
    # This cut of the wear lays the pools between the lamps and whoever walks
    # the hall. Water shows little but the lamps, and elsewhere it mirrors bare
    # ceiling and passes for a stain.
    u, v = x*.045+.72, y*.045+.50
    hollow = .62*tap(low, u, v, 2)+.38*tap(low, u, v, 1)-.10*(1-lane)
    cell = SIZE[1]/TEXELS[1], SIZE[0]/TEXELS[0]
    hollow = gaussian_filter(hollow, (ROUND/cell[0], ROUND/cell[1]), mode='nearest')
    fine = zoom(hollow, 4, order=1, grid_mode=True, mode='nearest') > EDGE
    piece, _ = label(fine)
    area = np.bincount(piece.ravel())*cell[0]*cell[1]/16
    fine &= area[piece] > LEAST
    small = cell[0]/4, cell[1]/4
    out = distance_transform_edt(fine, small)-distance_transform_edt(~fine, small)
    out = out.reshape(TEXELS[1], 4, TEXELS[0], 4).mean((1, 3))
    return np.round(255*np.clip(out/REACH+.5, 0, 1)).astype('uint8')


class Pools:
    """row_stone.hlsl's spill, read from the same two textures."""

    def __init__(self, patch, grey):
        self.full, self.grey = patch, grey[..., None]/255

    def __call__(self, x, y):
        pond = tap(self.grey, np.clip((x-AT[0])/SIZE[0], 0, .9999), np.clip((y-AT[1])/SIZE[1], 0, .9999))
        return _step(0, BRINK, REACH*(pond-.5)+LAP*(tap(self.full, x*1.7+.41, y*1.7+.09)-.5))


def flags(bay=2):
    """The stones of one bay as they were laid: x, X, y, Y, top, colour."""
    g, laid, real = Yard(7721+bay*31), [], glass_row.cut

    def note(g, x, X, y, Y, z, Z, mat, *a, **k):
        laid.append((x, X, y, Y, Z, *mat))
        return real(g, x, X, y, Y, z, Z, mat, *a, **k)
    glass_row.cut = note
    try:
        for x, X, y, Y, h, H, market in glass_row.zones(*glass_row.BAYS[bay-1:bay+1]):
            glass_row.lay(g, x, X, y, Y, market)
    finally:
        glass_row.cut = real
    return np.array(laid)


def seams(laid):
    """Centre lines of the open joints: along each course, then across it."""
    rows = np.unique(laid[:, 2:4].round(6), axis=0)
    out = []
    # The hall and the street beside it have courses of their own.
    for l, r in rows:
        s = laid[abs(laid[:, 2]-l) < 1e-5]
        for l2, r2 in rows:
            n = laid[abs(laid[:, 2]-l2) < 1e-5]
            x, X = max(s[:, 0].min(), n[:, 0].min()), min(s[:, 1].max(), n[:, 1].max())
            if 0 < l2-r < .02 and X-x > .1:
                out.append(((x, (r+l2)/2), (X, (r+l2)/2)))
    for l, r in rows:
        s = laid[abs(laid[:, 2]-l) < 1e-5]
        s = s[np.argsort(s[:, 0])]
        for a, b in zip(s, s[1:]):
            if abs(b[0]-a[1]) < .02:
                x = (a[1]+b[0])/2
                out.append(((x, l), (x, r)))
    return out


def beside(laid, line, side):
    """Colour of the stone on one side of each point along a joint."""
    q = line+side
    out = np.maximum(np.maximum(laid[:, 0]-q[:, None, 0], q[:, None, 0]-laid[:, 1]),
                     np.maximum(laid[:, 2]-q[:, None, 1], q[:, None, 1]-laid[:, 3]))
    return laid[out.argmin(1), 5:9]


def build(lib, patch):
    grey = basin(patch)
    Image.fromarray(np.repeat(grey[..., None], 3, 2)).save(lib.d/'T_MarketSpill.png')
    lib.texture('T_MarketSpill', 'cascade')
    wet = Pools(patch, grey)
    P, T, C, n, laid = [], [], [], 0, flags()
    span = len(ACROSS)*2
    for a, b in seams(laid):
        a, b = np.array(a), np.array(b)
        length = np.linalg.norm(b-a)
        m = max(2, int(np.ceil(length/STEP))+1)
        s = np.linspace(0, 1, m)[:, None]
        line = a+(b-a)*s
        side = np.array([-(b-a)[1], (b-a)[0]])/length
        left, right = beside(laid, line, -side*.03), beside(laid, line, side*.03)
        offs = [-w for w, _ in ACROSS[::-1]]+[w for w, _ in ACROSS]
        tone = [(left, s) for _, s in ACROSS[::-1]]+[(right, s) for _, s in ACROSS]
        w = wet(line[:, 0], line[:, 1])
        near = np.maximum(w, np.maximum(np.r_[0, w[:-1]], np.r_[w[1:], 0]))
        z = np.where(w > .5, LEVEL, LEVEL-SUNK*(1-np.clip(w*2, 0, 1)))
        for i in np.flatnonzero((near[:-1] > .02) & (near[1:] > .02) & ((w[:-1] > .02) | (w[1:] > .02))):
            for k in (i, i+1):
                P += [np.r_[line[k]+side*o, z[k]] for o in offs]
                C += [np.r_[c[k][:3]*s, c[k][3]] for c, s in tone]
            for j in range(span-1):
                T += [[n+j, n+span+j, n+span+j+1], [n+j, n+span+j+1, n+j+1]]
            n += 2*span
    p, t, c = np.array(P), np.array(T), np.array(C)
    assert len(t), 'no pool crosses a joint'
    lib.add('SM_MarketSpill', 'M_RowStone', p, t, uv=p[:, :2], c=c, n=np.tile([0., 0., 1.], (len(p), 1)))
    return p, t
