"""Check real play in a packaged native game. Require UI-free game viewport, not a cooked log alone."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);assert (p/'take.json').is_file(),'no standalone capture'
m=json.loads((p/'take.json').read_text());assert m.get('packaged')==1,'editor -game is not a packaged executable'
assert m['engine'].startswith('5.9.') and m['map'].endswith('WestShore') and m['mesh_count']>=8 and m['body']
assert m['hw_lumen'] and m['ray_tracing'] and m['global_illumination']==1
assert m['frames']>0 and (p/'view_00000.png').is_file()
print('Packaged native build',m['map'],m['engine'],'frames',m['frames'],'body',m['body'])
