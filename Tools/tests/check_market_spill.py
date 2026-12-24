"""The water in the joints lies where the shader pools it, under the arrises.

usage: check_market_spill.py MARKET_ART T_PATCH.png
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, label

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
from assets import load
import market_spill as spill

v, t = load(Path(sys.argv[1])/'SM_MarketSpill.bin')
p = v[:, :3].astype(float)
patch = np.asarray(Image.open(sys.argv[2]).convert('RGB'), float)/255
grey = np.asarray(Image.open(Path(sys.argv[1])/'T_MarketSpill.png'))[..., 0]
assert (grey == spill.basin(patch)).all(), 'the map is not the one the joints were closed from'
laid, wet = spill.flags(), spill.Pools(patch, grey)
assert p[:, 2].max() < laid[:, 4].min()-.0005, 'water over the flags'
f = p[t]
n = np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0])
assert (n[:, 2] > 0).all(), 'the water faces the ground'
span = 2*len(spill.ACROSS)
mid = p.reshape(-1, 2*span, 3).mean(1)
gap = np.min([np.maximum(np.maximum(x-mid[:, 0], mid[:, 0]-X), np.maximum(y-mid[:, 1], mid[:, 1]-Y))
              for x, X, y, Y, *_ in laid], axis=0)
assert (gap > .0005).all(), 'water laid on a stone, not between two'
near = np.max([wet(mid[:, 0]+a, mid[:, 1]+b) for a in (-.016, 0, .016) for b in (-.016, 0, .016)], axis=0)
assert (near > 0).all(), 'water in a joint with no pool beside it'
# Dark in the gap, and the colour of the stones where it runs out under them.
hue = v[:, 14:17].astype(float).reshape(-1, span, 3)
assert (hue[:, span//2-1:span//2+1].max(2) < .02).all(), 'the gap is filled with something pale'
assert (np.diff(hue.mean(2)[:, span//2:], axis=1) >= 0).all() and (np.diff(hue.mean(2)[:, :span//2], axis=1) <= 0).all(), 'a stripe in the water'
for s in laid[(laid[:, 0] > 50) & (laid[:, 1] < 56)]:
    q = p.reshape(-1, span, 3)[:, [0, -1]].reshape(-1, 3)
    k = (q[:, 0] > s[0]) & (q[:, 0] < s[1]) & (q[:, 1] > s[2]) & (q[:, 1] < s[3])
    tone = hue[:, [0, -1]].reshape(-1, 3)[k]
    assert not k.any() or abs(tone-s[5:8]).max() < .004 or (abs(tone-s[5:8]).max(1) < .004).mean() > .9, ('water of another colour than its stone', s)
# The two recipes share their numbers; neither may drift alone.
code = (root/'Tools/expedition/shaders/row_stone.hlsl').read_text()
for s in ('(plan-float2(42.,-14.5))/float2(13.,4.7)', 'plan*1.7+float2(.41,.09)',
          'shore=.24*(pond-.5)+.022*(lap.r-.5)', 'smoothstep(0.,.004,shore)*lane'):
    assert s in code, ('the shader pools somewhere else now', s)
assert (spill.AT, spill.SIZE, spill.REACH, spill.BRINK, spill.LAP) == ((42., -14.5), (13., 4.7), .24, .004, .022)
# A few whole pools with round outlines, not a scatter of ragged ones.
x, y = np.meshgrid(np.arange(42, 55, .01), np.arange(-14.4, -9.9, .01))
deep = wet(x, y) > .5
piece, count = label(deep)
area = np.bincount(piece.ravel())[1:]*1e-4
edge = np.array([(m & ~binary_erosion(m)).sum()*.01 for m in (piece == i+1 for i in range(count))])
print('pools', area.round(2), 'edge over a circle\'s', (edge/(2*np.sqrt(np.pi*area))).round(2))
assert 3 <= count <= 9 and 1.2 < area.sum() < 2.6 and area.min() > .02, 'a scatter of drops'
assert (edge < 1.45*2*np.sqrt(np.pi*area)).all(), 'a ragged stain'
# Every joint a pool crosses is closed, along the courses as well as across.
open_, all_ = 0, 0
for a, b in spill.seams(laid):
    s = np.linspace(0, 1, max(3, int(np.hypot(b[0]-a[0], b[1]-a[1])/.03)))[1:-1, None]
    q = np.array(a)+(np.array(b)-a)*s
    q = q[wet(q[:, 0], q[:, 1]) > .9]
    if len(q):
        d = np.min(np.hypot(q[:, None, 0]-mid[None, :, 0], q[:, None, 1]-mid[None, :, 1]), axis=1)
        open_, all_ = open_+(d > .02).sum(), all_+len(q)
assert all_ and open_ <= .02*all_, ('a pool crosses an open joint', open_, all_)
print('joint water %.1f m, %d quads' % (len(mid)*spill.STEP, len(mid)))
