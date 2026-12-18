"""Controls listed by the station must also work on touch. No UI during walking.
Check the actual HTML contract; runtime gestures are tested against the live game.
"""
from pathlib import Path
from html.parser import HTMLParser
import re,sys
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parents[1]/'relay/web'
class Panel(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.words=[]
 def handle_starttag(self,k,attrs):
  pair=dict(attrs)
  if pair.get('id'):self.ids.append(pair['id'])
 def handle_data(self,t):self.words.append(t)
q=Panel();q.feed((p/'coast.html').read_text());words=' '.join(q.words)
assert len(set(q.ids))==len(q.ids)
assert 'Shift + J' in words and 'rope' in words.lower() and 'climb' in words.lower(),'missing directions after the beach'
assert 'follow' in q.ids and 'focus' in q.ids,'no route and zoom controls for touch'
js=(p/'field.js').read_text()
assert set(re.findall(r"by\('([^']+)'\)",js))<=set(q.ids)
assert 'KeyJ:4194304' in js and 'KeyQ:512' in js
print('Field station: unique controls and trail, climb and return bindings')
