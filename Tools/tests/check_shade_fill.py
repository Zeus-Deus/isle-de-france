"""Water in a shadow keeps some body colour, and its shadow edge is filtered.
usage: check_shade_fill.py ART/focus
"""
from pathlib import Path
import json
import re
import sys

sea = next(m for m in json.loads((Path(sys.argv[1])/'manifest.json').read_text())['materials'] if m['name'] == 'M_WestPass')
block = next(b for b in sea['blocks'] if 'Parallax' in b['outputs'])
code = block['code']
fill = float(block['inputs']['ShadeFill'][2:])
assert 1. <= fill <= 2., 'ink in the shade, or a veil over the rocks'
line = re.search(r'Glow\+=ShadeFill\*[^;]+;', code).group(0)
assert 'saturate(1.-foam)' in line and 'saturate(1.-wakeSkin)' in line, 'foam must not glow'
assert code.index(line) > code.rindex('Glow='), 'overwritten after it is added'

config = (Path(__file__).resolve().parents[2]/'Config/DefaultEngine.ini').read_text().splitlines()
for key in ('ShadersSupportVSMFiltering', 'VSMFiltering'):
    assert 'r.Water.SingleLayer.%s=1' % key in config, 'shadow edges on the sea are stepped without ' + key
print('shade fill %.1f, filtered shadow edges' % fill)
