"""Never project full-size parallel ridges into the fine-grained patches.
Inspect actual filtered scan spectra and reconstructed grain normals, not code strings.
"""
from pathlib import Path
import sys,numpy as np,cv2
p=Path(sys.argv[1]);a,b=[cv2.imread(str(p/f'T_Sand{f}.png'),-1) for f in ('','N')]
assert a.shape==b.shape==(4096,4096,3)
print('Carbonate RGB50',np.median(a[:,:,::-1],axis=(0,1)));c=a[:,:,1].astype('f');r=b[:,:,1].astype('f')
def scale(v):
 return [v.std(),*(np.mean((v-np.roll(v,d,axis=0))**2)**.5 for d in (1,4,16,64)),*(np.mean((v-np.roll(v,d,axis=1))**2)**.5 for d in (16,64))]
w,z=map(np.asarray,(scale(c),scale(r)));print('G and tangent Y: RMS, differences Y1/4/16/64, X16/64',np.round([w,z],2))
assert .81<z[1]/z[4]<1.05 and .86<z[6]/z[4]<1.19,'wind ridges dominate the grain normal'
assert 5.2<z[0]<14.5 and 6.1<w[0]<15.3 and 201<np.median(c)<222 and w[3]/w[1]<1.38,'clipped grain range or uneven sand grade'
assert np.mean(np.abs(c[0]-c[-1]))<1.6*np.mean(np.abs(np.diff(c,axis=0)))
assert np.mean(np.abs(r[0]-r[-1]))<1.6*np.mean(np.abs(np.diff(r,axis=0)))
assert np.percentile(abs(np.linalg.norm((b[::4,::4].astype('f')-127.5)/127.5,axis=2)-1.),95)<.014
