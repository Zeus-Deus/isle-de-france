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
steps, power = re.search(r'pow\(float\(stepIdx\)/(\d+)\.,([\d.]+)\)', code).groups()
steps, power = int(steps), float(power)
halves = int(re.search(r'halfIdx<(\d+)', code).group(1))
thick = float(re.search(r'metGap<(\.\d+) && metSeen>surfV\.z && !atArm\)stopAt=to', code).group(1))
slack = float(re.search(r'bool within=lastGap>(\.\d+) \|\| \(Straight>\.01 && ARM_AT\(RAY_UV\(rayAt\),seen\)\);', code).group(1))
assert '(1.-liftFilm)*BendRay*permit*ownThick;' in code, 'the engine halves the shift over a limb'
# A shift carried out in part lands beside what was searched for.
low, high = map(float, re.search(r'max\(1\.-smoothstep\(8\.,21\.,-edge\),1\.-smoothstep\(([\d.]+),([\d.]+),length\(surfaceHit\)\)\)', code).groups())
assert low >= 1.2, 'the bending is faded within reach of the hands'
assert code.count('ap=rayAt.z-seen;') == 2, 'skin nearer than the water is taken for clear water, and its rim is drawn'
assert 'floor(ViewportUVToBufferUV(uv)*' in code, 'blended depth is a false wall round every finger'

# The same search in a slice: camera at 0, water .18 down, sand 1.2 down, and
# three fingers of 1.6 cm with gaps between them.
water, bed, eta = .18, 1.2, 1/1.333
fingers = [(.04+.028*i, .056+.028*i, .30, .316) for i in range(3)]


def first(x):
    """depth of whatever stands along a straight sight line of slope x"""
    z = np.full_like(x, bed)
    for lo, hi, top, _ in fingers:
        z = np.where((x*top >= lo) & (x*top <= hi), top, z)
    return z


x = np.linspace(-.4, 1.1, 6001)
s = x/np.sqrt(1+x*x)*eta
down = s/np.sqrt(1-s*s)
span = lambda p: water+(bed-water)*p
at = lambda p: (x*water+down*(span(p)-water))/span(p)
gap = lambda p: span(p)-first(at(p))
stop, slip, clear = np.full_like(x, np.nan), np.full_like(x, np.nan), np.zeros_like(x)
behind = np.zeros(x.shape, bool)
for i in range(1, steps+1):
    p = np.full_like(x, (i/steps)**power)
    going = np.isnan(stop)
    within = gap(p) > slack
    new = going & within & ~behind
    frm, to, met = clear.copy(), p.copy(), gap(p)
    for _ in range(halves):
        mid = .5*(frm+to)
        g = gap(mid)
        frm, to, met = np.where(g > slack, frm, mid), np.where(g > slack, mid, to), np.where(g > slack, g, met)
    stop = np.where(new & (met < thick), to, stop)
    slip = np.where(new & (met >= thick) & np.isnan(slip), frm, slip)
    behind = np.where(going, within, behind)
    clear = np.where(going & ~within, p, clear)
hidden = np.isnan(stop) & behind
shown = np.where(np.isnan(stop), False, first(at(np.nan_to_num(stop, nan=1.))) < bed-.01)
shown |= np.isnan(stop) & ~hidden & (first(at(np.ones_like(x))) < bed-.01)
true = np.zeros(x.shape, bool)
for lo, hi, top, low_side in fingers:
    for z in np.linspace(top, low_side, 9):
        here = x*water+down*(z-water)
        true |= (here >= lo) & (here <= hi)
runs = lambda m: int(np.sum(np.diff(m.astype(int)) == 1)+m[0])
wrong = np.sum(shown != true)/np.sum(true)
old = first(at(np.ones_like(x))) < bed-.01
print('three fingers seen as %d, %.0f%% wrong; without the search %.0f%%' % (runs(shown), 100*wrong, 100*np.sum(old != true)/np.sum(true)))
assert runs(shown) == runs(true) and wrong < .3 < np.sum(old != true)/np.sum(true)

# Beside a swimmer the shift is never faded towards the picture's edge. It is
# carried out whole, or as far as there is picture.
edge = re.search(r'float permit=lerp\(smoothstep\(\.22,2\.16,roomLeft\),saturate\(roomLeft\),\(1\.-smoothstep\(([\d.]+),([\d.]+),length\(surfaceHit\)\)\)\*smoothstep\((\.\d+),(\.\d+),abs\(ResolvedView\.ViewToClipNoAA\[2\]\[1\]\)\)\);', code)
assert edge, 'a shift faded near the edge of the picture tears the hands'
assert float(edge.group(1)) >= 1.2, 'the edge fade starts within reach of the hands'
# The strip below the picture is what the whole shift reads. Its share sets
# the view off centre by share/(2+share).
most = float(re.search(r'Most=([\d.]+);', (Path(__file__).resolve().parents[2]/'Source/Morne/LowView.h').read_text()).group(1))
assert float(edge.group(4)) <= most/(2+most), 'the full shift is never reached'
assert 'rays.y*=ResolvedView.ViewToClip[1][1]*unscaled.y' in code, 'bent too far up while the strip is drawn'
for name in ('wetplate', 'visor'):
    assert 'ViewToClipNoAA[2][1]' in (Path(__file__).resolve().parents[1]/'expedition/shaders'/(name+'.hlsl')).read_text(), name+' takes the middle of the picture for straight ahead'

# The swimmer's own arms are drawn where they are; legs, bed and boat are bent.
assert 'if(ownArm)projected=0.;' in code, 'a wave cuts the fingers off'
assert 'if(gap>.004 || arm)' in code, 'the shift lands on an arm and draws it twice'
assert 'stopAt<0. && !ownArm;++stepIdx' in code, 'giving up at the first arm cuts the bed at the fingertips'
low = float(block['inputs']['Straight'][2:])
assert .45 <= low <= .8, 'a stroke reaches .3 m under eyes that are .2 m over the water, and rocks lie deeper'
arm = re.search(r'#define ARM_AT\(uv,seen\) (.*)', code).group(1)
span = float(re.search(r'<([\d.]+) &&', arm).group(1))
assert .75 <= span <= 1.2, 'an arm is .6 m from the shoulder, and the eyes are above it'
assert not re.search(r'surfV|surfaceHit|depth|waveZ|bedV', arm), 'pixels that disagree on what is an arm draw it twice'

# Looking level, a tipped wave bends the view past all that is drawn. The view
# turns back at the edge instead of drawing the last row out in stripes.
assert block['inputs']['TurnBack'] == 'S:1' and 'else if(behind || leaves<1.)' in code, 'stripes at the foot of a level view'
assert 'float part=leaves*pow(' in code, 'the search looks for hands where nothing is drawn'
assert 'if(leaves<1. && Straight>.01 && ARM_AT(foldUV,SEEN_AT(foldUV)))folded=0.;' in code, 'the view turned back draws an arm twice'
reach_past = np.linspace(.2, 3., 400)           # where the ray ends, in pictures' heights past this pixel
room = .5
part = np.minimum(1., room/reach_past)
landed = reach_past*np.where(part < 1., np.maximum(0., 2.*part-1.), 1.)
assert landed.max() <= room+1e-9 and np.abs(np.diff(landed)).max() < .02, 'jumps, or leaves the picture'
assert np.mean(np.abs(np.diff(landed[(reach_past > room) & (reach_past < 2*room)])) > 1e-4) > .95, 'holds on to one row'

# Coral a metre down does not foam.
low, high = map(float, re.search(r'eddy\*=1\.-smoothstep\((\.\d+),(\.\d+),depth\);\nfloat edgeFoam=', code).groups())
assert low >= .16 and high <= .9, 'foam over the drowned heads, or none at the shore'
