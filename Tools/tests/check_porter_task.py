"""The porter's real skin against the jar, its frame, both counters and the paving.

usage: check_porter_task.py TRACE FITTED_DIR MARKET_ART ROW_ART
TRACE is `check_porter_task trace`. Hall metres throughout.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

trace, who, market, row = map(Path, sys.argv[1:])
rows = np.loadtxt(trace)
with np.load(who/'Tavi.npz') as z:
    d = {k: z[k] for k in z.files}
j, w = d['joint'].astype(int), d['weight']/255.
rest, par, ref = d['pivot'].astype(float), d['parent'], d['p'].astype(float)
lead = j[np.arange(len(j)), w.argmax(1)]


def skin(turns):
    rot = R.from_rotvec(turns, degrees=True).as_matrix()
    piv = rest.copy()
    for i in range(1, len(par)):
        piv[i] = piv[par[i]]+rot[par[i]]@(rest[i]-rest[par[i]])
        rot[i] = rot[par[i]]@rot[i]
    p = np.einsum('nkij,nkj->nki', rot[j], ref[:, None]-rest[j])+piv[j]
    return np.einsum('nk,nki->ni', w, p)


def points(folder, name, lo, hi, step=.012):
    v, t = load(folder/(name+'.bin'))
    f = v[:, :3].astype(float)[t]
    f = f[((f.max(1) > lo) & (f.min(1) < hi)).all(1)]
    n = np.maximum(1, np.ceil(np.linalg.norm(f.max(1)-f.min(1), axis=1)/step).astype(int))
    out = []
    for m in np.unique(n):
        a, b = np.meshgrid(np.arange(m+1), np.arange(m+1))
        q = a+b <= m
        u = np.stack((a[q], b[q], m-a[q]-b[q]), 1)/m
        g = f[n == m]
        nn = np.cross(g[:, 1]-g[:, 0], g[:, 2]-g[:, 0])
        nn /= np.linalg.norm(nn, axis=1)[:, None]+1e-15
        out.append(np.hstack((np.einsum('qk,fki->fqi', u, g).reshape(-1, 3), np.repeat(nn, len(u), 0))))
    return np.vstack(out) if out else np.empty((0, 6))


lo, hi = np.array([43., -11.6, .33]), np.array([53.6, -10.9, 2.3])
wall = np.vstack([points(row, 'SM_RowNorth2', lo, hi), points(market, 'SM_MarketStock', lo, hi), points(market, 'SM_MarketHood', lo, hi)]
                 + ([points(row, 'SM_RowNorth3', lo, hi)] if (row/'SM_RowNorth3.bin').exists() else []))
near = cKDTree(wall[:, :3])
jar = load(market/'SM_WaterJar.bin')[0][:, :3].astype(float)
wide = np.hypot(jar[:, 0], jar[:, 1])
tall = np.linspace(0, jar[:, 2].max(), 60)
girth = np.array([wide[abs(jar[:, 2]-h) < .02].max(initial=0.) for h in tall])
sling = load(row/'SM_FilterSling.bin')[0][:, :3].astype(float)
hand = np.isin(lead, np.r_[21:53])
torso = np.isin(lead, np.r_[1:5, 9, 10, 13:16, 18:21])
sole = ref[:, 2] < .004

deep, jarhit, foot, grip, last = [], [], [], [], None
for r in rows:
    clock, job, west, planted, yaw = r[:5]
    q = skin(r[8:8+183].reshape(61, 3))@R.from_euler('z', yaw, degrees=True).as_matrix().T+r[5:8]
    prop = r[191:203].reshape(2, 6)
    foot.append(q[sole, 2].min()-.32)
    use = np.flatnonzero((q[:, 1] > -11.45) & (q[:, 2] > .4))
    if len(use):
        dist, i = near.query(q[use], distance_upper_bound=.05)
        k = np.isfinite(dist)
        side = np.einsum('ij,ij->i', q[use][k]-wall[i[k], :3], wall[i[k], 3:])
        deep.append((side.min() if k.any() else 1., clock, job, west, lead[use][k][side.argmin()] if k.any() else -1))
    turn = R.from_rotvec(prop[1, 3:], degrees=True).as_matrix()
    local = (q-prop[1, :3])@turn
    on = (local[:, 2] > 0) & (local[:, 2] < jar[:, 2].max())
    gap = np.hypot(local[on, 0], local[on, 1])-np.interp(local[on, 2], tall, girth)
    jarhit.append((gap.min(), clock, job, west, lead[on][gap.argmin()]))
    if job in (2, 3):
        frame = R.from_rotvec(prop[0, 3:], degrees=True).as_matrix()
        a = (q[hand]-prop[0, :3])@frame
        for s in (-1, 1):
            post = a-[0, s*.186, 0]
            band = (post[:, 2] > .035) & (post[:, 2] < .128)
            grip.append(np.hypot(post[band, 0]-np.tan(np.radians(14))*(post[band, 2]-.094), post[band, 1]).min())
deep, jarhit = np.array(deep), np.array(jarhit)
print('samples', len(rows))
print('deepest into counter or goods, mm', (1000*deep[deep[:, 0].argmin()][0]).round(1), deep[deep[:, 0].argmin()][1:].round(2))
print('nearest skin to the jar, mm', (1000*jarhit[jarhit[:, 0].argmin()][0]).round(1), jarhit[jarhit[:, 0].argmin()][1:].round(2))
print('soles over the paving, mm', 1000*np.min(foot).round(5), 1000*np.max(foot).round(5))
print('hand to the centre of each post, mm', 1000*np.min(grip).round(5), 1000*np.max(grip).round(5))
assert deep[:, 0].min() > -.004, 'the porter goes into the counter'
assert jarhit[:, 0].min() > .002, 'the porter goes through the jar'
assert -.004 < np.min(foot) and np.max(foot) < .012, 'feet leave or enter the paving'
assert np.min(grip) > .015 and np.max(grip) < .024, 'the frame is not in the hands'
print('The jar, both counters, the paving and two hands agree.')
