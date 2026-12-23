"""Round things are shaded round and stripes are sewn, not smeared.

usage: check_market_finish.py ART_DIR
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

art = Path(sys.argv[1])
v, t = load(art/'SM_WaterJar.bin')
v = np.asarray(v, float)
wide = np.hypot(v[:, 0], v[:, 1])
body = (v[:, 2] > .02) & (v[:, 2] < .235) & (wide > .08)
_, g = np.unique(np.round(v[body, :3], 6), axis=0, return_inverse=True)
g = g.ravel()
worst = np.zeros(4)
for i in np.flatnonzero(np.bincount(g) > 1):
    q = v[body][g == i]
    bend = np.degrees(np.arccos(np.clip(q[:, 3:6]@q[0, 3:6], -1, 1))).max()
    worst = np.maximum(worst, [bend, np.ptp(q[:, 14:17], 0).max(), np.ptp(q[:, 10]), np.ptp(q[:, 11])])
print('jar joins: normal %.2f deg, colour %.4f, chart %.4f %.4f' % tuple(worst))
assert worst[0] < .5 and worst[1] < .002 and worst[2:].max() < 1e-4, 'a line down the jar'
out = v[body, :2]/wide[body, None]
assert ((v[body, 3:5]*out).sum(1) > .3).all(), 'the jar is inside out'

p, t = load(art/'SM_MarketAwning.bin')
p = np.asarray(p, float)
face = p[t]
assert (np.ptp(face[:, :, 14:17], axis=1).max() < .12), 'a stripe is blended across a triangle'
n = np.cross(face[:, 1, :3]-face[:, 0, :3], face[:, 2, :3]-face[:, 0, :3])
agree = np.einsum('ij,ij->i', n, face[:, :, 3:6].mean(1)) > 0

low = p[np.abs(p[:, 5]) > .97]
print('rolled foot vertices', len(low))
assert len(low) > 400 and (low[:, 5] < 0).all(), 'the cloth ends in a paper edge'
print('awning triangles', len(t), 'wound with their normal %.3f' % agree.mean())
assert agree.all() or not agree.any(), 'the cloth turns itself inside out'
stock, st = load(art/'SM_MarketStock.bin')
q = np.asarray(stock[:, :3], float)[np.asarray(st)]
s = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0])
same = np.einsum('ij,ij->i', s, np.asarray(stock[:, 3:6], float)[np.asarray(st)].mean(1)) > 0
print('stock wound with its normal %.3f' % same.mean())
assert abs(same.mean()-agree.mean()) < .02, 'cloth and stock face opposite ways'
q = np.asarray(stock[:, :3], float)
k = (q[:, 2] > 1.19) & (q[:, 2] < 1.40) & (abs(q[:, 1]+10.98) < .27) & (q[:, 0] > 41.5) & (q[:, 0] < 43.2)
x = np.sort(q[k, 0])
wide = np.flatnonzero(np.diff(x) > .012)
print('clear on the fruit counter, mm', [(round(x[i], 3), round(1000*(x[i+1]-x[i]))) for i in wide])
room = [x[i+1]-x[i] for i in wide if x[i] < 42.10]
assert room and max(room) > .035, 'the scale pan touches the fruit basket'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import re
light = (Path(__file__).resolve().parents[2]/'Source/Morne/RowLight.h').read_text().split('Bays[]={')[1]
lamps = np.array([[float(c) for c in m] for m in re.findall(r'\{([\d.]+),(-[\d.]+),([\d.]+),([\d.]+),([\d.]+?)\.?,(?:true|false)\}', light)])
got = []
for s in np.arange(46.5, 52.6, .25):
    for way in (1, -1):
        d = lamps[:, :3]-[s, -11.67, 1.90]
        n = np.linalg.norm(d, axis=1)
        fall = np.clip(1-(n/lamps[:, 3])**4, 0, 1)**2*lamps[:, 4]/(4*np.pi)/n**2
        got.append(max((np.clip(d@np.array([way*.766, c, 0]), 0, None)/n*fall).sum() for c in (.643, -.643)))
print('pendant light on the carrier, brighter cheek: median %.0f lux, darkest tenth %.0f' % (np.median(got), np.percentile(got, 10)))
# He walks from pool to pool, and west of 48 the lamp is behind him: dim there is
# right. What must not come back is a whole lane with no light on his face.
assert np.median(got) > 28, 'the carrier has no light on his face'
print('No join in the jar; the stripes are sewn.')
