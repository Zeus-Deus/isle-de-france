"""Verify a game capture's loaded world instead of treating render CVars as a picture."""
from pathlib import Path
import sys,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['hw_lumen']==1 and m['ray_tracing']==1
assert m.get('stands',0)>100,'missing loaded stand census'
assert m['instances']>5000 and m['mesh_count']>=8 and m['body']
assert m['scene_capture']==0 and m['postprocess_gi']==1
assert m['surface_shadows']==1 and m['sky_capture']>0 and m['working_hdr']
assert m['gi_active'] and m['rt_lumen_active'],'view did not resolve hardware Lumen'
print('View confirms Lumen HWRT and a populated game map:',m['instances'],'plants & props,',m['mesh_count'],'fixed meshes')
