"""A low, discontinuous displaced lip of grains must actually emerge above
soft sand in a planted stance. It must not be a decal or a solid rubber ring.
"""
from pathlib import Path
import sys,numpy as np,json
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());m={s['name']:s for s in lib['meshes']};assert {'SM_SoleBank','SM_SoleBankLeft'}<=set(m),'no actual grain margin on contact'
for k in ('SM_SoleBank','SM_SoleBankLeft'):
    assert m[k]['mat']=='M_Calcite' and not m[k]['collision']
    part=p/(k+'.bin');_,n,t,_=map(int,np.fromfile(part,'<u4',4));b=np.memmap(part,dtype='<f4',mode='r',offset=16,shape=(n,18));tri=np.memmap(part,dtype='<u4',mode='r',offset=16+n*72,shape=(t,3));assert n>1200 and np.isfinite(b).all() and tri.max()<n
    hull=p/(('SM_ShoeStrideLeft'if k.endswith('Left')else 'SM_ShoeStride')+'.bin');shoe=np.memmap(hull,dtype='<f4',mode='r',offset=16,shape=(int(np.fromfile(hull,'<u4',4)[1]),18));from scipy.spatial import cKDTree
    x,y,z=b[:,:3].T;high=z>.001;distance=cKDTree(shoe[shoe[:,2]<.023,:2]).query(b[high,:2])[0]
    print(k,'lift mm, > 1 mm share, p95 distance to rubber mm:',np.round([z.min()*1000,z.max()*1000,high.mean(),np.percentile(distance,95)*1000],3))
    assert z.min()<-.006 and .0031<z.max()<.008 and .05<high.mean()<.47
    assert np.percentile(distance,95)<.017 and np.percentile(distance,75)>.002
    assert np.max(abs(y))<.083 and np.ptp(x)>.248 and np.mean(b[high,5]>.45)>.76
    assert np.min(b[:,12])>2.2,'rim is too far into the submerged zone'
    if k=='SM_SoleBank':right=b[:,:3].copy()
    else:assert np.allclose(b[:,:3],right*[1,-1,1])
