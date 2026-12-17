"""The lee of the open sand is still part of the beach. Validate explicit
leaf scatter outside the old point sources, where creepers trap windfall.
Do not plant the clear wet side or cover the whole berm with uniform debris.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
p=Path(sys.argv[1]);stands=json.loads((p/'placement.json').read_text())['stands']
a=np.array([row for s in stands if s['mesh'].startswith('SM_Curl')for row in s['poses']]);x,y,z=a[:,:3].T*.01;b=y-coast(x)
near=(abs(x)<5.5)&(b>5.48)&(b<11.4);print('Curled windfall in the lee of the opening',int(near.sum()),'of',len(z));assert 55<near.sum()<285,'clearing artificially bare'
assert np.min(b)>5.25 and np.max(np.abs(Ground(p).height(x,y)-z))<.006
loc=np.array([x[near],y[near]]).T
q=cKDTree(loc).query(loc,k=2)[0][:,1];print('Median separation cm, gap cm',np.round(np.percentile(q*100,[50,92]),2))
assert .057<np.median(q)<.39 and np.percentile(q,92)>.31
sample=np.histogram2d(x[near],b[near],bins=(11,6),range=((-5.5,5.5),(5.48,11.4)))[0]
assert (sample==0).mean()>.28 and (sample>6).any() and np.count_nonzero(sample.sum(axis=0))>=4
