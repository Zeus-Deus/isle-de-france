"""The silt offshore is a cloud: its drift must never fold the chart into rings."""
from pathlib import Path
import re

import numpy as np

code = (Path(__file__).resolve().parents[1]/'expedition/shaders/sound.hlsl').read_text()
body = re.search(r'float2 meander=float2\((.*?)\);\n', code, re.S)
assert body, 'the drift is no longer a plain sum of long waves'
rows = body.group(1).split(',\n')
assert len(rows) == 2 and 'Texture' not in body.group(1), 'a detailed map bends the silt'
side = np.linspace(-700., 700., 2801)
x, y = np.meshgrid(side, side)
step = side[1]-side[0]
for clock in (0., 97., 380.):
    env = {'sin': np.sin, 'streamUV': type('P', (), {'x': x, 'y': y}), 'Clock': clock}
    ox, oy = (eval(re.sub(r'\s+', '', r), {'__builtins__': {}}, env) for r in rows)
    (oxy, oxx), (oyy, oyx) = np.gradient(ox, step), np.gradient(oy, step)
    area = (1+oxx)*(1+oyy)-oxy*oyx
    assert area.min() > .5, ('the silt folds over itself', float(area.min()))
    print('clock %3.0f: tightest squeeze %.2f, folds at 0' % (clock, area.min()))
for name, least in (('eddies', 5), ('falls', 6)):
    assert re.search(r'float4 %s=Texture2DSampleLevel\(' % name, code), name
assert 'eddyLod=max(5.' in code and 'fallLod=max(6.' in code, 'detail finer than a cloud has'
