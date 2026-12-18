"""The help stays outside the player's image. Give touch the same operations."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
html=(root/'coast.html').read_text();js=(root/'field.js').read_text()
assert 'id="launch-help"' in html,'no play guide for the launch'
contents=html.split('id="launch-help"')[1].split('</details>')[0].lower()
for term in ('ladder','case','26','wheel','w / s','a / d','stick','hold j','shift + j','stop','reverse','e','throttle'):
    assert term in contents,term
assert 'KeyJ:4194304' in js and 'KeyE:16' in js
print('Launch and deck controls share the field bindings; actual play required.')
