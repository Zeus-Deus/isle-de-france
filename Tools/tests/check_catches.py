"""No repeated still-life cluster. Multiple plausible strand catches should not
share identical offsets, stone proportions and compass bearings around every log."""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());m=plan['stands']
def placed(k):return np.array([a for s in m if s['mesh'].startswith('SM_Wrack'+k) for a in s['poses']])
wood=placed('Wood');loose=[placed(k) for k in ('Finger','Colony')];branches=np.array([[-.56,4.55],[-2.51,2.14],[5.83,4.29],[2.6,2.13],[-4.12,2.96],[-12.2,2.95],[17.12,6.03]])*100.
nearest=cKDTree(wood[:,:2]).query(branches);assert max(nearest[0])<.001,'maintain original logs'
wood=wood[nearest[1]];pairs=[]
for cl in loose:
 dist,index=cKDTree(cl[:,:2]).query(branches);d=cl[index,:2]-branches;pairs.append(dist);print('nearest offsets cm',d.round(1).tolist(),'scales',np.round(cl[index,6],2));assert len(np.unique(np.round(d,0),axis=0))>=6, 'same coral offsets at different locations'
print('Logs at original locations; size and close-pair counts',np.round(wood[:,6],2),np.sum(np.max(pairs,axis=0)<30))
assert np.ptp(wood[:,6])>.52 and np.ptp(wood[:,7]/wood[:,6])>.3 and 1<=np.sum(np.max(pairs,axis=0)<30)<=4
