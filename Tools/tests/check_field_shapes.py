"""Compare high-res source geometry without assuming a raster proxy for an untraced surface."""
from pathlib import Path
import hashlib,json,numpy as np,sys
p=Path(sys.argv[1]);report=json.loads(Path(sys.argv[2]).read_text());m=json.loads((p/'manifest.json').read_text())
assert set(report)==set(i['name']for g in m.values() for i in g)
for i in m['meshes']:
 f=p/i['file'];k=i['name'];v=report[k];magic,nv,nt,flags=map(int,np.fromfile(f,'<u4',4));assert magic==0x314d5349 and not flags
 points=np.memmap(f,'<f4','r',offset=16,shape=(nv,18))[:,:3]
 assert hashlib.md5((points*100).astype('<f4').tobytes()).hexdigest()==v['position_checksum'].lower(),k
 assert nt==v['triangles'] and i['mat']==v['material'] and i['nanite']==v['nanite'],k
 if not v.get('support_ray_tracing',True):
  assert k in ('SM_SeaBay','SM_SeaCrossing','SM_Swell') and not i['collision'] and not i['nanite'] and 'render_triangles' not in v,k
 if not i['nanite'] and nt<32000:assert 'render_triangles' not in v,k
 print(k,'triangles',nt,'single' if 'render_triangles' not in v else 'with proxy','traceable',v.get('support_ray_tracing','unrecorded'))
print('All',len(m['meshes']),'LOD0 source position arrays matched. Check proxy policy separately.')
