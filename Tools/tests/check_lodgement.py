"""Portable rock-and-sand contact control. Validate only the annulus on
exposed sand under the actual low basalt ledges, never the moving bore.
Preserve source normals and material IDs, leave the deep ocean untouched.
"""
from pathlib import Path
import sys,numpy as np,cv2,json
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());m=next(t for t in plan['materials'] if t['name']=='M_Calcite')['blocks'][0]
assert m['inputs'].get('Lodgement')=='T_StoneBed' and 'collarSlope' in m['code'],'missing fine quartz and shell rings around rocks'
a=cv2.imread(str(p/'T_StoneBed.png'),-1);assert a.shape==(2048,4096,4)
slopes=a[:,:,[2,1]].astype('f')*(2./255.)-1.;cover=a[:,:,3].astype('f')/255.;v=np.linalg.norm(slopes,axis=2);assert .0004<np.mean(cover>.08)<.176,'too few depressions or whole bay affected'
print('Active grains, contour slope, outer neutral, width px',np.round([np.mean(cover>.08),np.percentile(v[cover>.14],85),np.percentile(v[cover<.015],98),np.mean(cover[:64])],5));assert .042<np.percentile(v[cover>.14],85)<.88 and np.percentile(v[cover<.015],98)<.027
assert np.max(cover[[0,-1]])==0 and np.max(cover[:,[0,-1]])==0
assert np.ptp(a[:,:,0])>112 and (cover>.24).sum()>1500
