"""The touch and keyboard player must be able to do the same dive, unaided."""
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
h=(p/'coast.html').read_text();j=(p/'field.js').read_text();s=(p/'field.css').read_text()
assert 'id="dive-help"' in h,'no help for open-water controls'
body=h.split('id="dive-help"')[1].split('</details>')[0].lower()
for term in ('lamp','mask','cylinder','wrist','hold j','shift + j','rise','c','space','flotation','reef','rail','n','e','q'):
    assert term in body,term
assert 'Space:524288' in j and 'id="rise"' in h and '#rise' in s and 'Space' in h
assert 'KeyC:256' in j and 'KeyQ:512' in j and 'KeyN:32' in j
print('Legible trim and pressure controls on both inputs; verify actual browser movement and touch layout.')
