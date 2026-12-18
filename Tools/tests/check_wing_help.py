"""Verify guards for flight selection through the existing field station."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
html=(root/'coast.html').read_text();js=(root/'field.js').read_text()
assert 'id="sail-help"' in html and 'wind' in html.lower(),'no in-world return controls'
assert 'Turn' in html and 'A / D'in html and 'brake' in html.lower() and 'trim' in html.lower()
assert 'hold w' in html.lower() and 'release' in html.lower()
assert 'wing' in html.lower() and 'stick' in html and 'assist' in html.lower()
assert all(k in js for k in ('KeyJ:4194304','KeyA:4','KeyD:8','KeyW:1','KeyS:2','KeyE:16'))
print('Return controls share field bindings; check live input separately.')
