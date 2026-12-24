"""A swimmer's arm must be drawn once, and not under a sheet of foam.
usage: check_reach.py ART/focus
"""
from pathlib import Path
import json
import re
import sys

import numpy as np

sea = next(m for m in json.loads((Path(sys.argv[1])/'manifest.json').read_text())['materials'] if m['name'] == 'M_WestPass')
block = next(b for b in sea['blocks'] if 'Parallax' in b['outputs'])
code = block['code']
assert block['inputs']['Reach'] == 'S:1', 'the bent ray runs through whatever is in the water'
steps, halves = (int(re.search(p, code).group(1)) for p in (r'stepIdx<=(\d+)', r'halfIdx<(\d+)'))
thick = float(re.search(r'metGap<(\.\d+)\?to:from', code).group(1))
slack = float(re.search(r'gap>(\.\d+) && seen>surfV\.z', code).group(1))
assert '(1.-liftFilm)*BendRay*permit*ownThick;' in code, 'the engine halves the shift over a limb'

# The same march in a slice: camera at 0, water 0.35 down, sand 1.5 down, an
# arm 9 cm thick between. Every sight line that ends on the arm must be one
# that really bends on to it, and each part of the arm is met at most once.
water, bed, arm, eta = .35, 1.5, (.05, .25, .62, .71), 1/1.333


def first(x):
    """depth of whatever stands along a straight sight line of slope x"""
    lo, hi, top, _ = arm
    return np.where((x*top >= lo) & (x*top <= hi), top, bed)


x = np.linspace(-.9, .9, 4001)
s = x/np.sqrt(1+x*x)*eta
down = s/np.sqrt(1-s*s)
at = lambda z: (x*water+down*(z-water))/z
met = np.full_like(x, np.nan)
clear = np.zeros_like(x)
span = lambda p: water+(bed-water)*p
for i in range(1, steps+1):
    p = i/steps
    gap = span(p)-first(at(span(p)))
    hit = np.isnan(met) & (gap > slack)
    clear = np.where(np.isnan(met) & ~hit, p, clear)
    met = np.where(hit, p, met)
to, frm, gaps = met.copy(), clear.copy(), span(np.nan_to_num(met, nan=1.))-first(at(span(np.nan_to_num(met, nan=1.))))
for _ in range(halves):
    mid = .5*(to+frm)
    gap = span(np.nan_to_num(mid, nan=1.))-first(at(span(np.nan_to_num(mid, nan=1.))))
    inside = gap > slack
    to, frm, gaps = np.where(inside, mid, to), np.where(inside, frm, mid), np.where(inside, gap, gaps)
stop = np.where(np.isnan(met), 1., np.where(gaps < thick, to, frm))
shown = first(at(span(stop))) < bed-.01
true = x*water+down*(arm[2]-water)
true = (true >= arm[0]) & (true <= arm[1])
runs = int(np.sum(np.diff(shown.astype(int)) == 1)+shown[0])
wrong = np.mean(shown != true)
old = first(at(bed)) < bed-.01
print('arm seen in %d piece(s), %.1f%% of sight lines wrong; without the march %.1f%%' % (runs, 100*wrong, 100*np.mean(old != true)))
assert runs == 1 and wrong < .02 < np.mean(old != true)

# Coral a metre down does not foam.
low, high = map(float, re.search(r'eddy\*=1\.-smoothstep\((\.\d+),(\.\d+),depth\);\nfloat edgeFoam=', code).groups())
assert low >= .16 and high <= .9, 'foam over the drowned heads, or none at the shore'
