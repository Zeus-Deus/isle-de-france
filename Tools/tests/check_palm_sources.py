"""Readable art must retain the measured single-source surfaces even if another tool gets a far LOD."""
from pathlib import Path
import sys,json,hashlib,numpy as np
art,report=map(Path,sys.argv[1:]);m=json.loads((art/'manifest.json').read_bytes());r=json.loads(report.read_bytes());hands=['SM_TakeHold'+str(i)for i in range(1,4)]
assert set(r)==set(hands) and len(m['meshes'])==3
for k in hands:
    q=r[k];file=art/(k+'.bin');_,nv,nt,_=map(int,np.fromfile(file,'<u4',4))
    base=np.memmap(file,'<f4','r',offset=16,shape=(nv,18))
    assert hashlib.md5((base[:,:3]*100).astype('<f4').tobytes()).hexdigest()==q['position_checksum'].lower()
    assert q['triangles']==nt and nt>50000 and not q['nanite'] and q['material']=='M_Stride'
    # The workshop inspector only writes these when GetNumSourceModels()>1.
    assert 'render_triangles' not in q and 'switch_size' not in q
    print(k,nt,'triangles, unsimplified')
