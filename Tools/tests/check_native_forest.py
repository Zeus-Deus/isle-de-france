"""Verify native high-density UVs, hard edges and vertex channels survive import.
The original compact set is kept as a size-constrained fallback in the generator."""
from pathlib import Path
import sys,numpy as np,json
root=Path(sys.argv[1]);lib=json.loads((root/'compiled/manifest.json').read_text());meshes={v['name']:v for v in lib['meshes']}; materials={v['name']:v for v in lib['materials']}
for tag in 'ABCD':
 stem='SM_Filao'+tag+'Bark';m=meshes[stem];assert m['collision'] and m['nanite'] and materials[m['mat']]['nanite'],'near root clusters require virtualized geometry and collision'
 with np.load(root/('filao/out/'+stem+'.npz')) as q:
  p,t,uv,n=[q[key] for key in ('p','t','uv','n')];assert 127000<len(t)<425000
  assert np.isfinite(p).all() and np.allclose(np.linalg.norm(n,axis=1),1.,atol=.0002) and np.ptp(uv[t],axis=1).max()<1.15
  a,b,d=p[t].transpose(1,0,2);fn=np.cross(b-a,d-a);sgn=np.einsum('ij,ij->i',fn,n[t].sum(1));assert np.min(sgn)>0, (tag,np.min(sgn),(sgn<=0).sum())
  print(tag,len(t),'wood triangles, fused fans and separated UVs')
assert not meshes['SM_FilaoFarBark']['nanite']
