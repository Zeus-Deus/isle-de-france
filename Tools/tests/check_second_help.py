# Physical course / recovery cases. Use the same real controller for all stops.
from pathlib import Path
import sys
p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
h=(p/'coast.html').read_text();assert 'id="return-help"' in h,'no onward or withdrawal directions'
s=h.split('id="return-help"')[1].split('</details>')[0].lower()
for phrase in ['both photographs','case','second','engine','e','left','lamp','pull','shift + j','hold j','pause','swim','turn','next']:
 assert phrase in s,phrase
assert '<summary>'in s and not '<details open' in h
print('Optional instructions for the second bearing and return, without pre-opening a spoiler.')
