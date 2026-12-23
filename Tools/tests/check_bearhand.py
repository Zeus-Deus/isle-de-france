"""Check the bare two-post lift in exported wrist and sling space (mm).

Usage: check_bearhand.py SLING_AND_DISC OPEN_HAND POSES
Directories may coincide. Pass a single hand .bin for the loaded fit alone.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


# Independent of the recipe: centreline and facets of the two waxed posts.
S, C = np.sin(np.deg2rad(14.)), np.cos(np.deg2rad(14.))
UP = np.array([S, 0., C])
AHEAD = np.array([C, 0., -S])


def post(p, side):
    q = p - [0., side*186., 94.]
    return np.c_[q@AHEAD, q[:, 1]*side, q@UP+94.]


def load_fit(v, sling, seat, side):
    wrist, rot = seat
    x, y, h = post(sling[:, :3]*1000., side).T
    for level in (42, 57, 74, 92, 109, 125, 128):
        ring = (abs(h-level)<.001) & (np.hypot(x, y)<18.)
        assert ring.sum() == 33 and np.max(abs(np.hypot(x[ring], y[ring])-17.28)) < .001
    skin = np.where(v[:, 12]==5)[0]
    skin = skin[np.unique(v[skin, :3], axis=0, return_index=True)[1]]
    p = v[skin, :3].astype(float)*1000
    x, y, h = post(wrist+(p*[1, side, 1])@rot.T, side).T
    # Distance along closest facet normal (32-sided barrel).
    a = np.arctan2(y, x)
    half = np.pi/32
    gap = np.hypot(x, y)*np.cos(a%(2*half)-half)-17.28*np.cos(half)
    near = (gap>=0.) & (gap<.65) & (h>35.) & (h<128.)
    az = np.sort(a[near])
    arc = 360.-np.rad2deg(np.diff(np.r_[az, az[:1]+2*np.pi]).max()) if len(az) else 0.
    spread = np.ptp(h[near]) if near.any() else 0.
    print('post', side, 'skin samples', int(near.sum()), 'arc deg', round(arc, 2),
          'span mm', round(spread, 3), flush=True)
    assert arc > 230. and spread > 54., 'no sustained opposing wrap on the actual upright'
    for key, band in [('palm', y>14.), ('pads', y< -14.), ('thumb', (x< -9.) & (h>105.))]:
        hits = np.where(near & band)[0]
        assert len(hits)>=8, (key, 'no broad contact')
        j = hits[gap[hits].argmin()]
        print(key, len(hits), 'vertex', skin[j], 'local m', v[skin[j], :3].tolist(),
              'gap mm', round(gap[j], 4))


def coverage(sling, f, side):
    # Account for every triangle, not just vertices. The sets are convex:
    # central dish or far handle, low bridge and lashing, or turned pieces.
    p = sling[:, :3].astype(float)*1000
    x, y, h = post(p, side).T
    r = np.hypot(x, y)
    inside = (p[:, 1]*side<121.001)[f].all(1)
    bridge = ((p[:, 2]<31.) & (abs(p[:, 0])<35.))[f].all(1)
    covers = ((17., 33., 22.), (27., 128., 17.28), (128., 130.1, 18.), (130.1, 145., 24.))
    seen = inside | bridge
    for bottom, top, radius in covers:
        part = ((h>=bottom-.001) & (h<=top+.001) & (r<=radius+.001))[f].all(1)
        assert part.any()
        seen |= part
    assert seen.all(), ('unexpected sling triangles', np.where(~seen)[0][:10])
    # Bind the underside of the overhang, including the two edge radii.
    lip = (abs(h-130.1)<.001) & (r<24.)
    assert lip.sum()==66 and lip[f].all(1).sum()==64
    for radius in (18., 23.5):
        assert (lip & (abs(r-radius)<.001)).sum()==33
    return covers


def swept_gap(q, travel, bottom, top, radius):
    # q is an entire triangle soup in post coordinates at the inner stop.
    # Choose one fixed radial separating axis per swept prism. A positive
    # bound at all six endpoints protects the interior and all translations.
    centre = q[:, :, :2].mean(1)
    centre[:, 1] += np.clip(-centre[:, 1], 0., travel)
    norm = np.linalg.norm(centre, axis=1)
    direction = centre/np.maximum(norm[:, None], 1.e-10)
    projected = np.einsum('ijk,ik->ij', q[:, :, :2], direction).min(1)
    dr = projected+np.minimum(direction[:, 1]*travel, 0.)-radius
    h = q[:, :, 2]
    bound = np.maximum(dr, np.maximum(bottom-h.max(1), h.min(1)-top))
    return bound


def sweep(v, f, side, hi, lo, covers, disc_y):
    from bearhand import seat
    w, rot, scale = seat(side, lo)
    p = w*1000+(v[:, :3].astype(float)*scale)@rot.T*1000
    assert (p[:, 1]*side).min()>121.01
    bridge = np.maximum.reduce([p[f, 0].min(1)-35., -p[f, 0].max(1)-35., p[f, 2].min(1)-31.])
    assert bridge.min()>.01, bridge.min()
    pp = post(p, side)
    gaps = [swept_gap(pp[f], hi-lo, *cover).min()-.002 for cover in covers]
    print('sweep', side, hi, lo, 'disc/bridge/base/barrel/neck/crown lower bounds mm',
          np.round([(p[:, 1]*side).min()-disc_y, bridge.min(), *gaps], 4))
    assert min(gaps)>.01, gaps
    # Also sample the keys and seven interior stations for orientation and reach.
    samples = []
    for outside in np.linspace(hi, lo, 9):
        w, r, s = seat(side, outside)
        assert np.allclose(r.T@r, np.eye(3)) and np.linalg.det(r)>.999999
        assert np.array_equal(s, [1, side, 1]) and np.allclose(r[:, 0], [0, -side, 0])
        assert np.allclose(r[:, 2], AHEAD) and np.allclose(-side*r[:, 1], UP)
        assert np.allclose(post(w[None]*1000, side), [[-70., 38.+outside, 83.7]])
        assert np.linalg.norm(w-[-.49, .197*side, .34]) < .588
        assert np.linalg.norm(w-[-.37, .197*side, .25]) < .588
        x, y, h = post(w*1000+(v[:, :3].astype(float)*s)@r.T*1000, side).T
        samples.append((np.hypot(x, y)[(h>35.) & (h<128.)]-17.28).min())
    print('barrel vertex minima mm', np.round(samples, 3))
    return samples


def verify_stream(v, f):
    assert np.isfinite(v).all() and f.max()<len(v) and len(np.unique(f))==len(v)
    assert len(f)<100000 and set(v[:, 12])=={5., 6.} and not np.any(v[:, 13])
    assert (np.ptp(v[f, 12], axis=1)==0).all()
    assert np.all((v[:, 14:]>=0.) & (v[:, 14:]<=1.))
    assert np.allclose(v[v[:, 12]==5, 14:].mean(0), [.315, .15, .094, .51], atol=.05)
    assert np.allclose(v[v[:, 12]==6, 14:].mean(0), [.49, .26, .20, .36], atol=.06)
    n, t = v[:, 3:6], v[:, 6:9]
    assert np.allclose(np.linalg.norm(n, axis=1), 1.) and np.allclose(np.linalg.norm(t, axis=1), 1.)
    assert abs((n*t).sum(1)).max()<1.e-5 and (abs(v[:, 9])==1.).all()
    a, b, c = v[f].astype(float).transpose(1, 0, 2)
    normal = np.cross(b[:, :3]-a[:, :3], c[:, :3]-a[:, :3])
    area = np.linalg.norm(normal, axis=1)
    dot = np.einsum('ij,ikj->ik', normal/area[:, None], n[f])
    u, w = b[:, 10:12]-a[:, 10:12], c[:, 10:12]-a[:, 10:12]
    uv = u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0]
    print('triangles', len(f), 'minimum normal dot, doubled area mm², UV det',
          dot.min(), area.min()*1.e6, uv.min())
    assert dot.min()>.2 and area.min()>1.e-9 and uv.min()>1.e-8
    assert np.all(uv/area>50.), 'UV collapse'
    # Check tangent orientation per corner, not just orthonormality; also
    # reject edge-on charts if UV storage is reduced to half precision.
    e, g = b[:, :3]-a[:, :3], c[:, :3]-a[:, :3]
    along = e*w[:, 1:]-g*u[:, 1:]
    across = g*u[:, :1]-e*w[:, :1]
    bitangent = np.cross(n, t)*v[:, 9:10]
    for direction, frame in ((along, t), (across, bitangent)):
        projected = np.einsum('ij,ikj->ik', direction, frame[f])
        assert (projected>.2*np.linalg.norm(direction, axis=1)[:, None]).all()
    h = v[:, 10:12].astype('f2').astype(float)[f]
    ab, ac = h[:, 1]-h[:, 0], h[:, 2]-h[:, 0]
    assert np.all(ab[:, 0]*ac[:, 1]>ac[:, 0]*ab[:, 1]), 'collapsed half UV'


def topology(v, f):
    # UV splits are not physical boundaries. Require one spherical skin
    # and five individually closed nail plates, no welded finger loops.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    p, unique, index = np.unique(v[:, :3], axis=0, return_index=True, return_inverse=True)
    q = index.reshape(-1)[f]
    edges = np.vstack([q[:, [i, (i+1)%3]] for i in range(3)])
    keys = edges[:, 0]*len(p)+edges[:, 1]
    reverse = edges[:, 1]*len(p)+edges[:, 0]
    assert len(np.unique(keys))==len(keys) and np.array_equal(np.sort(keys), np.sort(reverse))
    graph = coo_matrix((np.ones(len(keys)), edges.T), shape=(len(p),)*2)
    count, group = connected_components(graph, directed=False)
    assert count==6
    tag = v[unique, 12]
    skin = np.unique(group[tag==5.])
    assert len(skin)==1 and len(np.unique(group[tag==6.]))==5
    for k in range(count):
        mask = group==k
        a, b, c = p[q[mask[q[:, 0]]]].astype(float).transpose(1, 0, 2)
        assert np.einsum('ij,ij->', a, np.cross(b, c))>0., 'inside out'
        assert 2*mask.sum()-mask[q[:, 0]].sum()==4, ('fused digits or hole', k)
    return p.astype(float)*1000, q, group, int(skin[0])


def intersections(p, q):
    """Non-neighbour triangle SAT. Keep coplanar edge normals as well."""
    from scipy.spatial import cKDTree
    tri = p[q]
    lo, hi = tri.min(1), tri.max(1)
    centre = (lo+hi)*.5
    radius = np.linalg.norm(hi-centre, axis=1)
    tree = cKDTree(centre)
    for first in range(0, len(q), 3000):
        rows = slice(first, first+3000)
        near = tree.query_ball_point(centre[rows], radius[rows]+radius.max())
        a = np.repeat(np.arange(first, first+len(near)), list(map(len, near)))
        b = np.concatenate(near)
        use = (a<b) & (lo[a]<=hi[b]).all(1) & (hi[a]>=lo[b]).all(1)
        a, b = a[use], b[use]
        separated = (q[a, :, None]!=q[b, None, :]).all((1, 2))
        a, b = a[separated], b[separated]
        u, v = tri[a], tri[b]
        e, g = np.roll(u, 1, axis=1)-u, np.roll(v, 1, axis=1)-v
        n = np.cross(e[:, :1], e[:, 1:2])
        m = np.cross(g[:, :1], g[:, 1:2])
        axes = np.concatenate((n, m, np.cross(e, n), np.cross(g, m),
                               np.cross(e[:, :, None], g[:, None, :]).reshape(len(u), 9, 3)), axis=1)
        s = np.einsum('ijk,ilk->ijl', axes, u)
        t = np.einsum('ijk,ilk->ijl', axes, v)
        hit = ((s.max(2)>=t.min(2)) & (t.max(2)>=s.min(2))).all(1)
        yield a[hit], b[hit]


def digits(v, f, rays):
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist
    p, q, group, skin = topology(v, f)
    ids = np.array([i for i in np.unique(group) if i!=skin])
    centres = np.array([p[group==i].mean(0) for i in ids])
    cost = cdist(rays[:, -1, :3], centres)
    rows, order = linear_sum_assignment(cost)
    assert cost[rows, order].max()<13., 'nail away from digit'
    # Distinguish embedded cuticles from contacts with other fingers:
    # only skin at the same distal ray may meet a plate.
    tip_group = ids[order][cdist(p[q].mean(1), rays[:, -1, :3]).argmin(1)]
    piece = group[q[:, 0]]
    beds = set()
    for a, b in intersections(p, q):
        allowed = ((piece[a]==skin) & (piece[b]==tip_group[a]) |
                   (piece[b]==skin) & (piece[a]==tip_group[b]))
        assert allowed.all(), ('crossing faces', a[~allowed][:8], b[~allowed][:8])
        beds.update(piece[a])
        beds.update(piece[b])
    assert len(beds)==6, 'unseated nail'
    return centres[order]


def support(v, side):
    from bearhand import seat
    w, r, s = seat(side)
    skin = np.where(v[:, 12]==5.)[0]
    skin = skin[np.unique(v[skin, :3], axis=0, return_index=True)[1]]
    p = post(w*1000+(v[skin, :3].astype(float)*s)@r.T*1000, side)
    x, y, h = p.T
    radial = np.hypot(x, y)
    # Inside the inscribed radius, outside the neck; projected onto the
    # annular underside rather than the curved side of the crown.
    lip = (radial>18.1) & (radial<23.3) & (x< -12.) & (h>129.45) & (h<130.1)
    assert lip.sum()>=5 and np.ptp(y[lip])>6., 'thumb not supporting lip'
    j = np.where(lip)[0][h[lip].argmax()]
    print('thumb beneath lip', int(lip.sum()), 'vertex', skin[j], 'local m',
          v[skin[j], :3].tolist(), 'gap mm', round(130.1-h[j], 4))
    for key, level in zip(('index', 'middle', 'ring', 'little'), (111., 92., 70., 52.)):
        hit = (y< -14.) & (abs(h-level)<8.) & (radial<17.84)
        assert hit.sum()>=3, (key, 'no opposing pad')
        print(key, 'unique pad samples', int(hit.sum()), 'min radial gap', round(radial[hit].min()-17.28, 4))


def timing():
    import bearhand
    keys = (.0, .145, .216, .290, .360, .460)
    assert tuple(bearhand.STOPS)==(84., 28., 18., 5., 0., 0.)
    times = np.unique(np.r_[np.linspace(0., .460, 461), keys])
    reverse = [bearhand.sample(t) for t in times[::-1]]
    values = []
    for t, backward in zip(times, reverse[::-1]):
        beat, d = bearhand.sample(t)
        assert (beat, d)==backward and beat==min(np.searchsorted(keys, t, 'right')-1, 4)
        assert bearhand.STOPS[beat+1]<=d<=bearhand.STOPS[beat]
        values.append(d)
    assert np.all(np.diff(values)<=1.e-10)
    assert np.allclose([bearhand.sample(k)[1] for k in keys], bearhand.STOPS)
    assert bearhand.sample(1.)==(4, 0.) and bearhand.sample(-.2)==(0, 84.)


def motion(poses, open_dir, covers):
    import bearhand
    import scull
    import json
    data = json.loads((poses/'manifest.json').read_text())
    wanted = [f'SM_BearHand{i}' for i in range(1, 5)]
    items = [m for m in data['meshes'] if m['name'] in wanted]
    assert sorted(m['name'] for m in items)==wanted
    assert all(m['mat']=='M_Stride' and not m['nanite'] and not m['collision'] and
               m['file']==m['name']+'.bin' for m in items)
    lengths = np.linalg.norm(np.diff(scull.pose()[:, :, :3], axis=1), axis=2)
    previous = None
    for i, (hi, lo) in enumerate(zip(bearhand.STOPS, bearhand.STOPS[1:])):
        v, f = load(poses/f'SM_BearHand{i}.bin' if i else open_dir/'SM_ScullHand.bin')
        print('pose', i)
        if i:
            verify_stream(v, f)
        rays = bearhand.articulate(i) if i else scull.pose()
        assert np.allclose(np.linalg.norm(np.diff(rays[:, :, :3], axis=1), axis=2), lengths)
        nails = digits(v, f, rays)
        assert (np.diff(nails[:4, 1])>15.).all(), 'crossed fingers'
        p = v[:, :3]*1000
        section = p[abs(p[:, 2])<1.]
        wrist = np.r_[section.min(0)[:2], section.max(0)[:2]]
        if previous is not None:
            jump = np.linalg.norm(nails-previous, axis=1)
            print('nail travel at switch mm', np.round(jump, 3), 'wrist section mm', np.round(wrist, 2))
            assert (nails[:4, 2]<previous[:4, 2]).all() and jump.max()<50.
            assert np.max(abs(wrist-open_wrist))<2.
        else:
            open_wrist = wrist
        previous = nails
        for side in (1, -1):
            parts, disc_y = covers[side]
            gaps = sweep(v, f, side, hi, lo, parts, disc_y)
            if i<3:
                assert min(gaps)>.65
            if i==4:
                support(v, side)
    timing()


def main(sling_dir, open_dir, poses):
    sling, sf = load(sling_dir/'SM_FilterSling.bin')
    path = poses if poses.is_file() else poses/'SM_BearHand4.bin'
    v, _ = load(path)
    for side in (1, -1):
        rot = np.column_stack(([0., -side, 0.], -side*UP, AHEAD))
        wrist = [0., side*224., 94.] - 10.3*UP - 70.*AHEAD
        load_fit(v, sling, (wrist, rot), side)
    if poses.is_file():
        return
    disc, _ = load(sling_dir/'SM_ClayDisc.bin')
    clay = disc[:, :3]*1000+[0., 0., 22.]
    assert np.allclose(clay[:, 2].min(), 22.) and np.allclose(clay[:, 2].max(), 68.)
    disc_y = np.abs(clay[:, 1]).max()
    assert disc_y<=109.001
    motion(poses, open_dir, {s: (coverage(sling, sf, s), disc_y) for s in (-1, 1)})


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
