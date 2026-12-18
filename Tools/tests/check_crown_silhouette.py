"""Require solid cover and fine, non-identical peripheral sprays at the far LOD."""
from pathlib import Path
import sys,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());cloud=[m for m in lib['meshes'] if m['name'].startswith('SM_Islet')]
profiles=[]
for m in cloud:
 v,t=load(p/m['file']);assert m['nanite'] and m['mat']=='M_Islet';a,b,c=v[t,:3].transpose(1,0,2)
 assert np.min(np.linalg.norm(np.cross(b-a,c-a),axis=1))>1.e-7
 e=np.c_[t.ravel(),np.roll(t,1,1).ravel()];groups,id=connected_components(coo_matrix((np.ones(len(e)),e.T),shape=(len(v),len(v))),directed=False)
 high=np.full((groups,3),-np.inf);low=-high;np.maximum.at(high,id,v[:,:3]);np.minimum.at(low,id,v[:,:3]);d=high-low
 spray=(d.max(1)<1.42)&(high[:,2]>2.0);dim=np.ptp(v[:,:3],axis=0);top=v[:,2].max();span=np.linalg.norm(dim[:2]);profiles.append([top/span,len(t),spray.sum()])
 print(m['name'],'groups, crownlets, ratio',groups,spray.sum(),round(top/span,2))
 assert spray.sum()>84 and groups>=175 and len(t)<12500,'uniform blobby silhouette'
 assert min(dim[:2])>6. and v[:,2].min()<-1.1 and np.max(np.linalg.norm(v[:,:2],axis=1))<11.85
assert len(profiles)>=6 and len(set(k[1] for k in profiles))>=5 and np.ptp(np.array(profiles)[:,0])>.3
