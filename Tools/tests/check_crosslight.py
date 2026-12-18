"""Canopy must open to the light and cliff, including reverse travel."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from traverse import Thread
p=Path(sys.argv[1]);q=json.loads((p/'placement.json').read_text());t=Thread()
wood=np.vstack([g['poses'] for g in q['stands'] if g['mesh'].startswith('SM_Copse') and g['mesh'].endswith('Wood')]);xy=wood[:,:2]*.01;u,k=t.kd.query(xy)
angle=t.d[k,:2];facing=np.degrees(np.arctan2(angle[:,1],angle[:,0]));s=t.s[k];near=(u<7.)&(s<440)
assert np.ptp(wood[near,6])>.515, 'too little variation in tree scale'
assert np.all((abs(s-225.)>11.)|(u>11.)), 'no break in canopy above the wash'
assert np.sum(near)>60 and np.sum(s>800)>10
clusters=np.histogram(s[near],np.arange(0.,420.,20.))[0];assert np.max(clusters)>np.min(clusters)*2
print('Copse count and near-branch patchiness',len(wood),clusters)
