"""Check that soft clusters accumulate around larger pieces, not just a spaced row."""
from pathlib import Path
import sys,numpy as np,json
p=Path(sys.argv[1]);e=json.loads((p/'placement.json').read_text());loc=np.array([pose for s in e['stands'] if s['mesh'].startswith(('SM_WrackGrass','SM_WrackSargassum')) for pose in s['poses']]);print('At branch:')
for x,y in [(-56,455),(-251,214),(583,429)]:
    n=loc[np.hypot(loc[:,0]-x,loc[:,1]-y)<46];print(x,y,len(n),'flat',sum(n[:,8]<.45),'range',np.round(np.ptp(n[:,6:],axis=0),2))
    assert len(n)>17 and sum(n[:,8]<.45)>6 and np.ptp(n[:,6])>.34,'untangled sparse row rather than catches'
print('Wrack accumulated against wood, with mixed fragments and a collapsed layer')
