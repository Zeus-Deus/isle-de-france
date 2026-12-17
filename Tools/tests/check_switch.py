"""View-flag proof: compare a physically identical site before and after the player GI switch."""
from pathlib import Path
import sys,json,csv,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='switch','missing player GI toggle trial'
rows=list(csv.DictReader((p/'route.csv').open()));assert len(rows)>=100
assert rows[0]['gi']=='1' and rows[-1]['gi']=='1' and len([r for r in rows if r['gi']=='0'])>30
assert sum(a['gi']!=b['gi'] for a,b in zip(rows,rows[1:]))==2
assert len(set((r['x'],r['y']) for r in rows))==1
assert m['postprocess_gi']==1
print('G key: in-game Lumen off and back on twice across',len(rows),'frames')
