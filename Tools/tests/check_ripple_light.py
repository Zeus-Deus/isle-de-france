"""The ripples beside the launch are lit from inside, and lose nothing on average."""
from pathlib import Path
import re

import numpy as np

here = Path(__file__).resolve().parents[1]/'expedition'
code = (here/'shaders/sound.hlsl').read_text()
line = re.search(r'float facing=clamp\(dot\(Nrm,toLight\)/\(Nrm\.z\*max\((\.\d+),toLight\.z\)\),(\.\d+),([\d.]+)\);', code)
assert line, 'the water is not lit by the way its faces turn'
least, low, high = map(float, line.groups())
gain = float(re.search(r"\['FaceLight'\]='S:([\d.]+)'", (here/'sounding.py').read_text()).group(1))
assert 0 < gain <= .55, 'blotches across the stern above this'
assert 'smoothstep(.2,.62,-inRay.z)' in code, 'as strong along the surface as straight down'
assert code.index('Scatter=lerp(Scatter,beam,atSea);') < code.index('Scatter*=lerp(1.,facing'), 'overwritten afterwards'
rng = np.random.default_rng(4)
sun = np.radians(11.4)
for slope in (.05, .10, .14):
    sx = rng.normal(0, slope/np.sqrt(2), 400000)
    facing = np.clip((sx*np.cos(sun)+np.sin(sun))/max(least, np.sin(sun)), low, high)
    lit = 1+gain*(facing-1)
    print('slope %.2f: mean %.3f, spread %.2f, darkest %.2f' % (slope, lit.mean(), lit.std(), lit.min()))
    assert abs(lit.mean()-1) < .06, 'the sea as a whole changes brightness'
    assert lit.min() > .55, 'black troughs'
