"""Check resolved lamella of coarse and fine bubble rafts. A moving colour
noise in the water normal is not a suitable source. Test the actual optical fields.
"""
from pathlib import Path
import sys,numpy as np,cv2,json
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q=next(t for t in m['materials'] if t['name']=='M_IndianOcean')['blocks'][0]
assert q['inputs'].get('Rafts')=='T_Rafts','no physical bubble sheet supplied'
f=next(t for t in m['textures'] if t['name']=='T_Rafts');assert f['mode']=='data'
a=cv2.imread(str(p/f['file']),-1)[:,:,[2,1,0,3]].astype('f')/255.
assert a.shape==(2048,2048,4)
print('RGBA average, std',a.mean((0,1)).round(3),a.std((0,1)).round(3))
for j in (0,1):
 c=a[:,:,j];v=(c>.60).astype('u1');cells=cv2.connectedComponentsWithStats(1-v,4)[2][1:,4];print(j,'clear domains, median px',len(cells),np.median(cells));assert len(cells)>250 and .06<v.mean()<.46 and c.std()>.18
 seam=np.r_[abs(c[0]-c[-1]),abs(c[:,0]-c[:,-1])];step=np.diff(c,axis=1);assert seam.mean()<1.26*abs(step).mean(),'tiling line'
assert a[:,:,2].std()>.165 and a[:,:,3].std()>.13
assert 'T_Rafts' not in next(t for t in m['materials'] if t['name']=='M_Calcite')['blocks'][0]['inputs'].values(),'do not paint white foam on exposed dry sand'
assert 'shearUV' in q['code'] and 'residualRaft' in q['code']
