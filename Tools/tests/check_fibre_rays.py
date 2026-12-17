"""Weathered longitudinal rays must survive averaging over a few mm.
Check the scale of the actual packed material fields rather than fitting
one take: on our extracted limb UVs one period spans ~72 x 132 mm.
Check the coarser contrast as well as clamping and anisotropy.
"""
from pathlib import Path
import sys,cv2,numpy as np

def bands(d):
    m,n=[cv2.imread(str(d/f'T_WrackFibre_{t}.png'))[:,:,::-1].astype('f')/255 for t in 'MN']
    assert m.shape==n.shape==(512,512,3)
    results=[]
    for scale in [4,8,16,24]:
        x,y=[cv2.resize(t,(512//scale,512//scale),interpolation=cv2.INTER_AREA) for t in (m,n)]
        r=x[:,:,0]; slope=2*y[:,:,0]-1
        dx,dy=[np.abs(np.diff(r,axis=j)) for j in (1,0)]
        results.append([r.mean(),r.std(),dx.mean()/dy.mean(),slope.std(),np.percentile(r,7),np.mean(r<.21)])
    print(d.name,'Reflectance multiplier, SD, across : along, lateral slope SD, q07, deep checks',np.round(results,4))
    return np.array(results)

a,b=map(bands,map(Path,sys.argv[1:3]))
assert np.min(b[1:,1]/a[1:,1])>1.17 and np.min(b[1:,2]/a[1:,2])>1.18,'bare branch reads as smooth ivory when averaged'
assert np.min(b[2:,3]/a[2:,3])>1.18 and np.max(b[:,3])<.39, 'lost relief or serrated sides'
assert np.max(b[:,0]/a[:,0])<1.01 and np.min(b[:,0]/a[:,0])>.86 and np.max(b[:,5])<.04,'artificially darkened grain'
