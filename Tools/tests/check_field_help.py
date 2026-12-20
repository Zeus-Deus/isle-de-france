"""Controls for screen readers, keyboard and touch must share the same actions.
Model an actual mobile layout separately in a browser with a live session."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
html=(root/'coast.html').read_text();css=''.join((root/'field.css').read_text().split())
assert '.touch#keys{display:none}'in css,'physical keyboard reference hides touch directions'
assert '<kbd>N</kbd>' in html and 'field book' in html and 'Tap' in html
assert 'id="gestures"' in html
phone=html.split('id="gestures"')[1].split('</dl>')[0]
for cue in ('drag','stick','hold','rope','page','crouch','closer'):assert cue in phone.lower(),cue
for helptext in (phone,html.split('id="keys"')[1].split('</dl>')[0]):
    assert 'Noémie' in helptext and 'E / J' in helptext and 'field set' in helptext
assert 'mouse' not in phone.lower() and 'shift' not in phone.lower()
assert 'inert' in (root/'field.js').read_text()
assert 'background:#0c1714;' in css,'underlying text bleeds through the control sheet'
assert 'text-wrap:balance' in css and '#mobilebutton:active' in css,'missing touch feedback or narrow-copy wrap'
print('Distinct keyboard and touch help, field controls complete')
