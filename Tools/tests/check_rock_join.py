"""Prepared physical joint weathering input, tested against the exact
prior out/ and native art chart. Scarp colour remains exposed to live sky and
key: this operation does not encode time, sun, shadow, or surface radiance.
"""
from pathlib import Path
import sys,hashlib,numpy as np
p=Path(sys.argv[1]);d=Path(sys.argv[2]);offset=[]
for region in ('North','South'):
 name='SM_Brabant'+region;f=p/(name+'.npz');s=np.load(f);v=s['p'];a=s['uv1'];t=s['t'];g=d/(name+'.bin');_,n,nt,_=map(int,np.fromfile(g,'<u4',4));b=np.memmap(g,'<f4',mode='r',offset=16,shape=(n,18));assert len(v)==n and len(t)==nt
 assert np.array_equal(a,b[:,12:14]) and np.array_equal(v,b[:,:3]),'packed joint data disagrees with geometry'
 edges=np.linalg.norm(np.diff(a[t].reshape(len(t),3,2),axis=1),axis=2);offset.append(np.quantile(edges,[.75,.95,.99,.999]));assert np.mean(edges>.4)<.035,'overly harsh weathering edge'
print('Matched physical shader data, along-triangle UV slope', np.round(offset,3))
