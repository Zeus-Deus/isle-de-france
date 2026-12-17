"""Check authored beached details against the triangle surface, not nominal sea level."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]); get=Ground(p).height; plan=json.loads((p/'placement.json').read_text());w=[i for s in plan['stands'] if s['mesh'].startswith('SM_Wrack') for i in s['poses']]
a=np.array(w);x,y,z=a[:,:3].T*.01
q=get(x,y);e=z-q
assert np.isfinite(e).all() and len(e)>700 and (e<.001).all() and (e>-.008).all()
print(len(w),'objects at local surface, offsets (mm)',np.round(np.percentile(e*1000,[0,50,100]),3))
