"""The stocked market must leave every walking strip, crossing and the copy bench free.

usage: check_market_stock.py ART_DIR [PROJECT]
"""
import json
from pathlib import Path
import re
import sys

import numpy as np

root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
from assets import load
import market_stock as stock

art = Path(sys.argv[1])
assert (art/'SM_MarketStock.bin').is_file(), 'the counters are bare'
v, t = load(art/'SM_MarketStock.bin')
p = v[:, :3].astype(float)
assert np.isfinite(v).all() and p[:, 2].min() > .30 and p[:, 2].max() < 3.0
f = p[t]
area = np.linalg.norm(np.cross(f[:, 1]-f[:, 0], f[:, 2]-f[:, 0]), axis=1)
print('triangles', len(t), 'degenerate', int((area < 1e-12).sum()))
assert len(t) < 900000
lo, hi = f.min(1), f.max(1)

# Body-centre strips from the header, not a second copy of the plan.
header = (root/'Source/Morne/GlassRow.h').read_text()
names = {k: float(x) for k, x in re.findall(r'(\w+)=(-?[\d.]+)(?=[,;])', header)}
block = header.split('Strips[]={')[1].split('};')[0]
strips = [[eval(a, {'__builtins__': {}}, names) for a in s.split(',')] for s in re.findall(r'\{([^{}]+)\}', block)]
assert len(strips) == 20
low = lo[:, 2] < 2.16
for x, X, y, Y in strips:
    # Waist-high counters already stand closer than a shoulder; test the
    # torso radius the masonry itself respects on the aisle side.
    hit = low & (hi[:, 0] > x-.17) & (lo[:, 0] < X+.17) & (hi[:, 1] > y-.17) & (lo[:, 1] < Y+.17)
    assert not hit.any(), ('stock in the way', (x, X, y, Y), f[hit][0].round(2).tolist())
bench = low & (hi[:, 0] > 47.72) & (lo[:, 0] < 49.42) & (lo[:, 1] > -12.4) & (lo[:, 2] > .4)
assert not bench.any(), 'stock on the copy bench'

# Fruit has to rest on the basket or on other fruit, never on air.
from market_stock import settle, guava, Kit
k = Kit()
guava(k, np.zeros(3), 1., np.random.default_rng(3))
skin = k.parts[0][0]
round_ = np.linalg.norm(skin, axis=1)
assert .050 < round_.min() and round_.max() < .0625 and len(skin) > 1200, 'fruit is faceted or off its centre'
tone = k.parts[0][4][:, :3].mean(1)
assert tone.max() < 2.2*tone.min(), 'a pale cap on dark fruit reads as an eye'
for seed in range(6):
    at = settle(11, .060, .225, .115, np.random.default_rng(seed))
    assert len(at) == 11
    for i, c in enumerate(at):
        gap = [np.linalg.norm(c-o)-.120 for o in at[:i]]
        assert min(gap, default=1.) > -.0025, ('fruit inside fruit', seed, i, min(gap))
        touching = sum(d < .0025 for d in gap)
        wall = .225*(.76+.2*np.clip(c[2]/.115, 0, 1))-.012-.060-np.hypot(*c[:2]) < .0025
        assert c[2] < .0825 or touching+wall >= 2, ('fruit in the air', seed, i, c.round(3).tolist(), touching)

g = np.concatenate([load(art/n)[0] for n in ('SM_MarketGlow.bin', 'SM_MarketFire.bin') if (art/n).exists()])
light = (root/'Source/Morne/RowLight.h').read_text().split('Bays[]={')[1]
bays = [tuple(map(float, m)) for m in re.findall(r'\{([\d.]+),(-[\d.]+),([\d.]+),', light)]
bays = [b for b in bays if 26.7 < b[0] < 57.6]
q = g[:, :3].astype(float)
assert len(bays) == 7
for b in bays:
    near = q[np.linalg.norm(q-b, axis=1) < .2]
    assert len(near) and abs((near.min(0)+near.max(0))/2-b).max() < .004, ('lamp without its light', b)
text = (root/'Source/Morne/RowLight.h').read_text()
warm = [w == 'true' for x, w in re.findall(r'\{([\d.]+),-[\d.]+,[\d.]+,[\d.]+,[\d.]+?\.?,(true|false)\}', light) if 26.7 < float(x) < 57.6]
for b, oil in zip(bays, warm):
    k = np.linalg.norm(q-b, axis=1) < .2
    part, hue = g[k, 12:14].astype(float), g[k, 14:18].astype(float)
    fire = part[:, 0] > .5
    assert fire.any() and (~fire).any() and part.min() >= 0 and part.max() <= 1, ('no flame, or no glass', b)
    tips = [part[fire & (abs(hue[:, 3]-w) < 1e-4)][:, 1].max() for w in np.unique(hue[fire, 3].round(5))]
    assert len(tips) == 3 and min(tips) > .99, ('three wicks, each on its own beat', b, tips)
    # lamp_bowl.hlsl, square on, in its brightest channel.
    up, near = part[~fire, 1], part[~fire, 0]/.45
    if oil:
        wet = 1-np.clip((up-.60)/.04, 0, 1)
        lit = np.exp(-.10*(.95+.75*wet))*(20+30*up+46*near*(.35+.65*up))
    else:
        lit = 27+14*up+48*near*(.22+.78*up)
    print('lamp %.2f: glass %.0f to %.0f' % (b[0], lit.min(), lit.max()))
    # Round the bowl at one height: lobes under the wicks leave a dark stripe.
    spot = q[k][~fire]
    away, drop = np.hypot(*(spot[:, :2]-b[:2]).T), spot[:, 2]-b[2]
    for level in np.unique(drop.round(3)):
        belt = lit[(abs(drop-level) < .0008) & (away > .035)]
        assert len(belt) < 12 or belt.min() > .74*belt.max(), ('a dark stripe down the bowl', b, level, belt.min(), belt.max())
    foot, lip = lit[up < .15].mean(), lit[up > .85].mean()
    assert lip > 1.3*foot and 10 < foot and lip < 95, ('glass the flame does not light, or a white ball', b, foot, lip)
    assert (np.median(hue[:, 0]/hue[:, 2]) > 2.) == oil, ('the flame is not the colour of its light', b)
assert 'Stalls[]={' in text, 'nothing lights the face behind the fruit'
stalls = [tuple(map(float, m)) for m in re.findall(r'\{([\d.]+),(-[\d.]+),([\d.]+),', text.split('Stalls[]={')[1].split('};')[0])]
for b in stalls:
    near = q[np.linalg.norm(q-b, axis=1) < .09]
    assert len(near) and abs((near.min(0)+near.max(0))/2-b).max() < .004, ('lantern without its light', b)
    # Bent over the goods, a face is lit from below its own height; and from
    # across the counter (eye 1.91, face 1.80) the lamp must stay under the line.
    assert b[2]+.15 < 1.78, ('a lamp in front of a face', b)
    goods, _ = load(art/'SM_MarketStock.bin')
    p = goods[:, :3].astype(float)
    p = p[np.hypot(*(p[:, :2]-b[:2]).T) < .068]
    assert not (p[:, 2] > b[2]-.31).any(), ('goods inside the lamp', b, p[:, 2].max())
    k = np.linalg.norm(q-b, axis=1) < .09
    part = g[k, 12:14].astype(float)
    assert (part[:, 0] > .5).any() and part[part[:, 0] < .5, 1].max() > .5, ('a lantern that is out', b)
cpp = (root/'Source/Morne/FreightWorks.cpp').read_text()
assert all(n in cpp for n in ('SM_MarketStock', 'SM_MarketHood', 'SM_MarketGlow')), 'not mounted'
assert 'TEXT("SM_MarketFire"),TEXT("M_MarketFlame")' in cpp and 'Lit->SetLightingChannels(false,false,true)' in cpp, 'bleached by their own light'
# The hoods' shade is carried by the light, and is the shade of the hood drawn.
shade = (root/'Source/Morne/LampShade.h').read_text()
bowl, rim, above = (float(re.search(n+r'=(\.\d+)', shade)[1]) for n in ('Bowl', 'Rim', 'Above'))
assert abs(rim-max(r for _, r in stock.HOOD)) < 1e-9 and 'turned(k, (x, y, z+%s), Z, HOOD' % ('%.3f' % above).lstrip('0') in Path(stock.__file__).read_text(), 'the shade of another hood'
assert 'SetIESTexture(Hood)' in cpp and 'SetWorldRotation(FRotator(-90.,0.,0.))' in cpp, 'light through the hoods'
kinds = {m['name']: m['kind'] for m in json.loads((art/'manifest.json').read_text())['materials']}
assert kinds['M_MarketFlame'] == 'flame' and kinds['M_MarketBowl'] == 'surface', 'a flame with a hard edge'
assert 'Flame ? BLEND_Additive' in (root/'Source/MorneWorkshop/ShoreGraph.cpp').read_text(), 'the workshop paints flames solid'
assert 'KeepOutside' in (root/'Source/Morne/Intake.cpp').read_text(), 'the seabed still comes through the market wall'
print('Market stocked; 20 strips, the copy bench and seven pendants agree with the plan.')
