"""Cloth that hangs: a small sheet of threads let fall until it rests.

Folds drawn as waves gave aprons like cut board. Here a sheet has a length it
cannot stretch past, a little stiffness, weight, and things to lie against.
"""
import numpy as np


def links(shape, flat):
    """Pairs of points that keep their distance, in groups that share no point."""
    nx, ny = shape
    at = np.arange(nx*ny).reshape(nx, ny)
    flat = flat.reshape(-1, 2)
    out = []
    for di, dj, hold in ((1, 0, 1.), (0, 1, 1.), (1, 1, .30), (1, -1, .30), (2, 0, .07), (0, 2, .07)):
        a = at[:nx-di, max(0, -dj):ny-max(0, dj)]
        b = at[di:, max(0, dj):ny+min(0, dj)]
        i, j = np.indices(a.shape)
        turn = (i//di) % 2 if di else (j//dj) % 2
        for c in (0, 1):
            m = turn == c
            out.append((a[m], b[m], np.linalg.norm(flat[b[m]]-flat[a[m]], axis=1), hold))
    return out


def stretch(p, flat):
    """How far the worst thread, and one in a hundred, is drawn past its length."""
    e = np.concatenate([(np.linalg.norm(np.diff(p, axis=i), axis=-1)/np.linalg.norm(np.diff(flat, axis=i), axis=-1)).ravel() for i in (0, 1)])
    return float(e.max()), float(np.quantile(e, .99))


def settle(start, flat, touch, held=(), rounds=2600, sweeps=5, step=.0025):
    """Let the sheet fall. `touch(p, old)` moves points out of whatever they meet.

    Many small steps: with few long ones the whole weight hung on two threads and
    drew them out twentyfold. `held` points also tether every other point, which
    cannot be further from them than the cloth between. Returns points and speed.
    """
    shape = start.shape[:2]
    p = start.reshape(-1, 3).copy()
    old = p.copy()
    pairs = links(shape, flat)
    cut = flat.reshape(-1, 2)
    tether = [(c, np.linalg.norm(cut-cut[c], axis=1)) for c in held]
    for n in range(rounds):
        # Heavier air towards the end, so that it comes to rest.
        v = (p-old)*(.996 if n < .6*rounds else .97)
        v *= np.minimum(1, .004/np.maximum(np.linalg.norm(v, axis=1), 1e-9))[:, None]
        old = p.copy()
        p += v
        p[:, 2] -= 9.81*step*step
        for _ in range(sweeps):
            for a, b, rest, hold in pairs:
                d = p[b]-p[a]
                far = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
                d *= (.5*hold*(far-rest)/far)[:, None]
                p[a] += d
                p[b] -= d
            for c, reach in tether:
                d = p-p[c]
                far = np.linalg.norm(d, axis=1)
                long = far > 1.01*reach
                long[c] = False
                p[long] = p[c]+d[long]*(1.01*reach[long]/far[long])[:, None]
            touch(p, old)
    return p.reshape(*shape, 3), float(np.linalg.norm(p-old, axis=1).max()/step)


def grip(p, old, met, hold=.6):
    """What touches something drags on it."""
    old[met] += hold*(p[met]-old[met])


def ease(p, passes=5):
    """A thread bends round something; it does not crease to a point."""
    for _ in range(passes):
        q = p.copy()
        q[1:-1] += .25*(p[:-2]+p[2:]-2*p[1:-1])
        p = q.copy()
        p[:, 1:-1] += .25*(q[:, :-2]+q[:, 2:]-2*q[:, 1:-1])
    return p


def normals(p):
    n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    return n/np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def apron(peg, wall, wide, long, rng, shape=(49, 57)):
    """Hung by its neck strap. x is away from the wall. Returns points, cloth metres."""
    u, v = np.meshgrid(np.linspace(-1, 1, shape[0]), np.linspace(0, 1, shape[1]), indexing='ij')
    h = v*long
    s = np.clip((h-.24)/.09, 0, 1)
    flat = np.stack((.5*wide*(.50+.50*s*s*(3-2*s))*u, h), -1)
    peg = np.asarray(peg, float)
    strap = .235
    ph = rng.uniform(0, 6, 3)
    ripple = .012+.007*np.sin(7*u+ph[0])+.004*np.sin(15*u+ph[1]+2*v)
    p = np.stack((wall+.012+ripple, peg[1]+flat[..., 0]*.80, peg[2]-.17-h), -1)
    corner = np.array([0, (shape[0]-1)*shape[1]])

    def touch(p, old):
        for c in corner:
            d = p[c]-peg
            far = np.linalg.norm(d)
            if far > strap:
                p[c] = peg+d*strap/far
        # A sewn top edge will not fold flat on itself.
        d = p[corner[1]]-p[corner[0]]
        far = np.linalg.norm(d)
        if far < .52*wide*.5:
            d *= .5*(.52*wide*.5-far)/max(far, 1e-9)
            p[corner[0]] -= d
            p[corner[1]] += d
        met = p[:, 0] < wall+.005
        p[met, 0] = wall+.005
        grip(p, old, met, .25)

    p, moving = settle(p, flat, touch, corner)
    return ease(p), flat, moving


def cover(at, r, h, bench, wall, rng, size=.345, turn=.45, shape=(57, 57)):
    """A cloth thrown over a full basket. y grows towards the wall."""
    at = np.asarray(at, float)
    g = np.stack(np.meshgrid(*[np.linspace(-.5, .5, n)*size for n in shape], indexing='ij'), -1)
    c, s = np.cos(turn), np.sin(turn)
    q = g@np.array([[c, s], [-s, c]])
    bread = [(rng.uniform(-.06, .06), rng.uniform(-.06, .06), rng.uniform(.030, .052)) for _ in range(5)]
    # The plait stands 13 mm over the basket's height and as far outside it.
    rim, r = at[2]+h+.020, r+.008

    def heap(x, y):
        # Filled to the middle: the loaves under it are heaped, not level.
        z = rim-.002+.040*np.clip(1-(x*x+y*y)/(.85*r)**2, 0, 1)
        for a, b, up in bread:
            z = np.maximum(z, rim+.004+up*np.sqrt(np.clip(1-((x-a)**2+(y-b)**2)/.055**2, 0, 1))+.012)
        return z

    p = np.stack((at[0]+q[..., 0]+.01, at[1]+q[..., 1]-.006, np.full(shape, rim+.055)), -1)
    p[..., 2] += .004*np.sin(31*g[..., 0]+1)*np.sin(27*g[..., 1])

    def touch(p, old):
        d = p[:, :2]-at[:2]
        far = np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        inside = far < r+.006
        z = heap(d[:, 0], d[:, 1])
        # Out by the nearer way. Always up, and the edge never hung over the rim.
        over = inside & (p[:, 2] < z) & (z-p[:, 2] <= r+.006-far)
        p[over, 2] = z[over]
        side = inside & (p[:, 2] < z) & ~over
        p[side, :2] = at[:2]+d[side]*((r+.006)/far[side])[:, None]
        low = p[:, 2] < bench+.003
        p[low, 2] = bench+.003
        back = p[:, 1] > wall-.004
        p[back, 1] = wall-.004
        grip(p, old, over | side | low | back)

    p, moving = settle(p, g, touch)
    return ease(p), g, moving


def towel(peg, wall, wide, long, rng, shape=(45, 61)):
    """Hung from a peg by the tape in the middle of one end."""
    u, v = np.meshgrid(np.linspace(-1, 1, shape[0]), np.linspace(0, 1, shape[1]), indexing='ij')
    flat = np.stack((.5*wide*u, v*long), -1)
    peg = np.asarray(peg, float)
    ph = rng.uniform(0, 6, 2)
    out = .016+.010*np.sin(9*u+ph[0])+.005*np.sin(17*u+ph[1])
    p = np.stack((wall+.010+out, peg[1]+.45*flat[..., 0], peg[2]-.03-flat[..., 1]-.35*np.abs(flat[..., 0])), -1)
    tape = np.array([(shape[0]//2)*shape[1]])
    hung = peg-[.006, 0, .030]

    def touch(p, old):
        p[tape] = hung
        met = p[:, 0] < wall+.005
        p[met, 0] = wall+.005
        grip(p, old, met, .25)

    p, moving = settle(p, flat, touch, tape)
    return ease(p), flat, moving
