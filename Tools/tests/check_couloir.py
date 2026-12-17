"""Geometry-aligned west wall material. No arbitrary view, sun vector or
emissive gold. Verify registered weathering distinguishes the incised strips
from exposed edges within each rock triangle set.
"""
from pathlib import Path
import numpy as np,sys,json
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mat=next(i for i in plan['materials'] if i['name']=='M_Brabant');blk,=mat['blocks']
assert blk['inputs'].get('Drainage')=='UV1' and 'coolCouloir' in blk['code'],'no erosion-fed mineral weathering'
assert set(blk['outputs'])=={'Albedo','Nrm','Rough','Spec'} and not {'Eye','CameraOrigin','Time'}&set(blk['inputs'].values())
dist=[]
for half in ('North','South','Canopy'):
 f=p/('SM_Brabant'+half+'.bin');_,n,_,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));s=v[:,12:14]
 if half=='Canopy':assert np.max(abs(s))<1e-5;continue
 x,y,z=v[:,:3].T;zone=(x>-145)&(x<430)&(y<960)&(z>216)&(z<435);dist.append(s[zone]);assert np.isfinite(s).all() and s.min()>=0 and s.max()<=1
 assert np.max(abs(s[z<95]),initial=0.)<.003 and np.max(abs(s[y>1250]),initial=0.)<.003
u=np.vstack(dist);sheltered,exposed=u.T;print('Couloirs and exposed arrises',np.percentile(u,[5,50,80,96],axis=0).round(3));assert (sheltered>.56).mean()>.04 and (exposed>.3).mean()>.023,'flat basalt mask'
assert np.mean((sheltered>.55)&(exposed>.4))<.021,'damp and exposed simultaneously'
