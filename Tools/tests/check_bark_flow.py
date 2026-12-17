"""A score on the UV seams of the actual fused trunk, not on all foliage.
Both wedges of a shared edge must steer to the same bark field; areas where
a valid cylinder projects along the limb should retain the grain direction.
"""
from pathlib import Path
import sys,json,numpy as np
base=Path(sys.argv[1]);
for tag in 'ABCD':
    f=base/('SM_Filao'+tag+'Bark.bin');_,n,t,_=map(int,np.fromfile(f,'<u4',4));a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));tri=np.memmap(f,'<u4',mode='r',offset=16+n*72,shape=(t,3));p=a[:,:3];uv=a[:,10:12];mask=a[:,12];gain=a[:,13]
    _,idx,inv=np.unique(p,axis=0,return_index=True,return_inverse=True);du=uv-uv[idx[inv]];near=(p[:,2]>-.03)&(p[:,2]<3.2);seam=(abs(du-np.round(du)).max(1)>.001)&near
    print(tag,'UV breaks, min repair gain, area above half, unaffected',seam.sum(),np.round([mask[seam].min(),np.mean(mask[near]>.5),np.mean(mask[near]<.05)],4))
    assert seam.sum()>1000 and mask[seam].min()>.99 and np.allclose(mask,mask[idx[inv]]),'abrupt UV joins still visible on the bole'
    assert np.mean(mask[near]>.5)<.51 and np.mean(mask[near]<.05)>.22 and np.mean((mask[near]>.11)&(mask[near]<.87))>.061,'hard or wholesale orientation change'
    assert gain[near].max()>.85 and np.mean(gain[near])<.31 and np.allclose(gain,gain[idx[inv]])
recipe=next(m for m in json.loads((base/'manifest.json').read_text())['materials'] if m['name']=='M_FilaoBark')['blocks'][0]
assert recipe['inputs'].get('Crotch')=='UV1' and 'TangentToWorld' in recipe['code']
