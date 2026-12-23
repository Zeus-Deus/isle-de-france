"""Suri's real skin against the fruit, the counter, the stock and the paving.

usage: check_suri_task.py TRACE SURI_DIR MARKET_ART ROW_ART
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
with np.load(who/'Suri.npz') as z:
    d = {k: z[k] for k in z.files}
j, w = d['joint'].astype(int), d['weight']/255.
rest, par = d['pivot'].astype(float), d['parent']
lead = j[np.arange(len(j)), w.argmax(1)]
names = [str(b) for b in d['bones']]
ref = d['p'].astype(float)


def skin(turns):
    rot = R.from_rotvec(turns, degrees=True).as_matrix()
    piv = rest.copy()
    for i in range(1, len(par)):
        piv[i] = piv[par[i]]+rot[par[i]]@(rest[i]-rest[par[i]])
        rot[i] = rot[par[i]]@rot[i]
    p = np.einsum('nkij,nkj->nki', rot[j], ref[:, None]-rest[j])+piv[j]
    return np.einsum('nk,nki->ni', w, p)


def mesh(folder, name):
    v, t = load(folder/(name+'.bin'))
    return v[:, :3].astype(float), t


fruit, _ = mesh(market, 'SM_Guava')
size = np.linalg.norm(fruit, axis=1)
stock, st = mesh(market, 'SM_MarketStock')
north, nt = mesh(row, 'SM_RowNorth2')
box = np.array([[40.9, -11.35, .9], [42.25, -10.3, 1.75]])
obstacle = []
for v, t in ((stock, st), (north, nt), mesh(market, 'SM_MarketHood')):
    f = v[t]
    k = ((f.max(1) > box[0]) & (f.min(1) < box[1])).all(1)
    f = f[k]
    n = np.maximum(1, np.ceil(np.linalg.norm(f.max(1)-f.min(1), axis=1)/.012).astype(int))
    pts = []
    for m in np.unique(n):
        a, b = np.meshgrid(np.arange(m+1), np.arange(m+1))
        q = a+b <= m
        u = np.stack((a[q], b[q], m-a[q]-b[q]), 1)/m
        g = f[n == m]
        nn = np.cross(g[:, 1]-g[:, 0], g[:, 2]-g[:, 0])
        nn /= np.linalg.norm(nn, axis=1)[:, None]+1e-15
        pts.append(np.hstack((np.einsum('qk,fki->fqi', u, g).reshape(-1, 3), np.repeat(nn, len(u), 0))))
    obstacle.append(np.vstack(pts))
obstacle = np.vstack(obstacle)
tree = cKDTree(obstacle[:, :3])
hand = np.isin(lead, np.r_[21:53])
arm = np.isin(lead, [14, 15, 19, 20])
digits = [np.isin(lead, [names.index(f'{n}_0{k}_r') for k in (2, 3)]) for n in ('thumb', 'index', 'middle', 'ring', 'pinky')]
trunk = np.isin(lead, np.r_[1:7])
face = np.isin(lead, np.r_[18, 53:61])
sole = ref[:, 2] < .004
feet = None
gaps, deep, slide, stretch = [], [], [], []
first = {}
for r in rows:
    p = skin(r[12:].reshape(61, 3))
    q = p@R.from_euler('z', r[5], degrees=True).as_matrix().T+r[2:5]
    at = r[6:9]
    if r[1]:
        dist = np.linalg.norm(q-at, axis=1)
        gaps.append([dist[g].min()-size.max() for g in digits])
        assert dist[hand].min() > size.min()-.0025, ('fruit through the hand', r[0], dist[hand].min())
        assert dist[face | trunk].min() > .075, ('fruit in her clothes', r[0], dist[face | trunk].min())
    s = q[sole]
    feet = s if feet is None else feet
    slide.append(np.linalg.norm(s-feet, axis=1).max())
    assert abs(s[:, 2].min()-.32) < .003, ('foot off the paving', r[0], s[:, 2].min())
    # Hands and forearms may rest on the stone; they must not pass into it.
    k = np.flatnonzero(hand | arm)
    # An edge belongs to two faces. Skin is inside only if it is behind both.
    dd, i = tree.query(q[k], k=6, distance_upper_bound=.03)
    ok = np.isfinite(dd[:, 0])
    tie = dd[ok] < dd[ok][:, :1]+1e-4
    face_of = obstacle[np.where(tie, i[ok], i[ok][:, :1])]
    side = ((q[k][ok][:, None]-face_of[..., :3])*face_of[..., 3:]).sum(2).max(1)
    if ok.any():
        deep.append((side.min(), r[0], names[lead[k[ok][side.argmin()]]], q[k[ok][side.argmin()]].round(3).tolist()))
    belly = q[trunk & (q[:, 2] > 1.16)]
    assert belly[:, 1].min() > -10.70, ('leaning through the counter', r[0], belly[:, 1].min())
    stretch.append(q[:, 1].max())
gaps = np.array(gaps)
print('finger gaps mm, worst', (gaps.max(0)*1000).round(2), 'feet drift mm', round(max(slide)*1000, 3))
deep.sort()
print('deepest', deep[:4], 'behind her', round(max(stretch), 3))
assert gaps.max() < .004, 'open grip'
assert max(slide) < .004, 'sliding feet'
assert deep[0][0] > -.012, 'an arm goes through the counter or its fruit'
