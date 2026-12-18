"""Read the workshop's *reopened* render data, not just its build settings.
The last static mesh LOD may stay allocated outside the camera frustum.
"""
from pathlib import Path
import sys,json
import numpy as np
import hashlib

art=Path(sys.argv[1]);report=json.loads(Path(sys.argv[2]).read_text());required=[]
for m in json.loads((art/'manifest.json').read_text())['meshes']:
    name=m['name'];v=report[name];file=art/m['file']
    _,nv,nt,_=map(int,np.fromfile(file,'<u4',4))
    if nt<32000 or m['nanite'] or m['collision']:continue
    points=np.memmap(file,'<f4','r',offset=16,shape=(nv,18))[:,:3]
    assert hashlib.md5((points*100).astype('<f4').tobytes()).hexdigest()==v['position_checksum'].lower()
    assert v['triangles']==nt and v['material']==m['mat']
    assert 'render_triangles' in v and len(v['render_triangles'])==2, (name,'no coarse resident mesh')
    fine,coarse=v['render_triangles'];split=v['switch_size']
    print(name,nt,fine,coarse,round(coarse/fine,3),round(split,4))
    assert .97*nt<fine<=nt and .045*fine<=coarse<.27*fine
    assert .01<=split<=.042,'holding the equipment should always show its full detail'
    required.append([fine,coarse])
assert required
print('Native triangle counts before and after distance cut:',np.sum(required,axis=0))
