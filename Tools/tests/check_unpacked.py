"""The wave atlas is a physical data table with signed height in R. BC7
block fitting couples it to foam and produces spurious slopes near whitewater.
Qualify the post-reopen UE object, not just the input PNG."""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);r=json.loads((p/'package-scan.json').read_text())
a=r['textures'].get('T_Swash');assert a is not None, 'no authored runup table'
assert a['w']==a['h']==1024 and not a['srgb'] and a['exact'] and a['resident'],a
print('Uncompressed linear 1024 x 1024 resident runup atlas')
