"""The bakery end keeps every walking strip free, and nothing in it hangs in the air.

usage: check_bakery_end.py ART_DIR [PROJECT]
"""
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
from assets import load
import bakery_end as end

art = Path(sys.argv[1])
v, t = load(art/'SM_BakeryEnd.bin')
w, s = load(art/'SM_BakeryCloth.bin')
assert 10000 < len(s) < 90000
v, t = np.vstack((v, w)), np.vstack((t, np.asarray(s, np.int64)+len(v)))
p = v[:, :3].astype(float)
f = p[t]
assert np.isfinite(v).all() and len(t) < 320000
way = np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0])
# Where a split billet twists, a few slivers under 3 mm2 fold over. No more than that.
against = np.einsum('ij,ikj->ik', way, v[t][:, :, 3:6].astype(float)).sum(1) < 0
size = .5*np.linalg.norm(way, axis=1)
assert size[against].sum() < 1e-4 and size[against].max(initial=0) < 4e-6, ('inside out', size[against].sum())
assert p[:, 2].min() > .318 and p[:, 2].max() < 2.2, (p[:, 2].min(), p[:, 2].max())
assert p[:, 0].max() < end.EAST+.006 and p[:, 0].min() > end.WEST-.006 and p[:, 1].max() < end.NORTH+.006 and p[:, 1].min() > end.BACK-.006, 'through a wall'

header = (root/'Source/Morne/GlassRow.h').read_text()
names = {k: float(x) for k, x in re.findall(r'(\w+)=(-?[\d.]+)(?=[,;])', header)}
strips = [[eval(a, {'__builtins__': {}}, names) for a in s.split(',')] for s in re.findall(r'\{([^{}]+)\}', header.split('Strips[]={')[1].split('};')[0])]
assert len(strips) == 20
lo, hi = f.min(1), f.max(1)
for x, X, y, Y in strips:
    hit = (hi[:, 0] > x-.17) & (lo[:, 0] < X+.17) & (hi[:, 1] > y-.17) & (lo[:, 1] < Y+.17)
    assert not hit.any(), ('in the way', (x, X, y, Y), f[hit][0].round(3).tolist())

# Billets rest on the floor or on two others, and stay under the irons.
pile = end.woodpile(end.Smooth(), 97.13, 98.36, .50, np.random.default_rng(3))
assert len(pile) > 25
for i, (x, z, r) in enumerate(pile):
    under = sum(np.hypot(x-a, z-b) < r+s+.012 for a, b, s in pile[:i])
    assert z < end.FLOOR+.024+r+.012 or under >= 1, ('a billet in the air', x, z)
    assert z+r <= end.FLOOR+.50+1e-9

# The slate says what the bread on the bench is for: five trades, counted in fives.
assert len(end.OWED) == 5 and all(0 < n < 16 for _, n in end.OWED)

stone = {m['name']: m for m in json.loads((art/'manifest.json').read_text())['materials']}.get('M_RowStone')
if stone:
    block, = stone['blocks']
    assert block['inputs']['Pecked'] == 'T_Pecked' and 'bite*=lerp(' in block['code'], 'the wall has lost its tool marks'
    a = np.asarray(Image.open(art/'T_Pecked.png'), float)/255
    slope = 2.2*(a[..., :2]-.5)
    assert abs(slope.mean((0, 1))).max() < .02, 'the whole face leans'
    assert .15 < slope.std() < .40 and .08 < (a[..., 2] > .1).mean() < .30, 'smooth as plaster, or all holes'
    seam = [np.abs(a[0]-a[-1]).mean(), np.abs(a[:, 0]-a[:, -1]).mean()]
    assert max(seam) < 2.2*np.abs(np.diff(a, axis=0)).mean(), ('a seam where the map repeats', seam)
cpp = (root/'Source/Morne/FreightWorks.cpp').read_text()
assert 'Dress(TEXT("SM_BakeryEnd")' in cpp and 'Dress(TEXT("SM_BakeryCloth"),TEXT("M_BakeryCloth"))' in cpp, 'not mounted'
print('bakery end: 20 strips free,', len(pile), 'billets at rest, stone struck')
