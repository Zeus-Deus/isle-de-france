"""The mirror is softened for a swimmer only: not from the beach, the deck or below.
usage: check_near_mirror.py ART/focus
"""
from pathlib import Path
import json
import math
import re
import sys

sea = next(m for m in json.loads((Path(sys.argv[1])/'manifest.json').read_text())['materials'] if m['name'] == 'M_WestPass')
block = next(b for b in sea['blocks'] if 'Parallax' in b['outputs'])
code = block['code']
soft, faint = (float(block['inputs'][k][2:]) for k in ('SoftNear', 'FaintNear'))
assert .4 <= soft <= .6 and .3 <= faint <= .55, 'rags over the hands, or a sea of tinted glass'
low, high = map(float, re.search(r'smoothstep\((\.\d+),(\.\d+),eyeOver\)', code).groups())
near, far = map(float, re.search(r'smoothstep\((\.\d+),([\d.]+),length\(surfaceHit\)\)', code).groups())
assert code.index('Rough=max(Rough,SoftNear') > code.rindex('Rough=lerp('), 'set before the roughness is final'
assert code.index('Spec*=1.-FaintNear') > code.rindex('Spec=lerp('), 'set before the mirror is final'


def step(a, b, x):
    x = min(1., max(0., (x-a)/(b-a)))
    return x*x*(3-2*x)


def reach(eye, along):
    return min(1., max(0., 20*eye))*(1-step(low, high, eye))*(1-step(near, far, math.hypot(eye, along)))


assert reach(.15, .5) > .98 and reach(.20, .6) > .98, 'a swimmer still sees rags'
assert reach(.15, 3.) == 0., 'the open sea must keep its mirror'
assert max(reach(e, a/10) for e in (1., 1.7, 2.4) for a in range(40)) == 0., 'changed for someone standing'
assert max(reach(-e, a/10) for e in (.02, .5, 3.) for a in range(40)) == 0., 'changed from below'
print('softened for a swimmer within %.1f m only' % far)
