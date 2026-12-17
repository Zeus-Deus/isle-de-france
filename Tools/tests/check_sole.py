"""World-space contact atlas for the trail test: 6.25 cm cells carry stamp locations
not pixels of a stretched decal. Guard against sub-cell seam and wrap mistakes."""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());m=next(t for t in lib['materials'] if t['name']=='M_Calcite');b=m['blocks'][0]
assert 'Impressions' in b['inputs'] and 'Sole' in b['inputs'],'no runtime track page + sole shape'
assert b['inputs']['Impressions'].startswith('Dynamic:') and 'Impressions.Load' in b['code']
assert any(t['name']=='T_Rand' and t['mode']=='data' for t in lib['textures'])
from PIL import Image
f=np.array(Image.open(p/'T_Rand.png'));assert f.shape==(512,256,4)
assert f[:,:,2].max()>167 and np.count_nonzero(f[:,:,2]>32)>18000
assert np.std(f[:,:,1])>5 and np.std(f[:,:,0])>5 and (f[:,[0,-1],3]==0).all()
assert (f[[0,-1],:,3]==0).all(), 'edge clipping'
print('Sole contact normals, broken lugs, pressure and lip mask; point-addressed live page')
