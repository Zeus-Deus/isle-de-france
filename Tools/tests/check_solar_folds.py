"""A narrower angular kernel should concentrate ridges without moving the
wave, lifting total flux, or filling the bright tail with clipped samples.
Measure the encoded flux and its spatial gradients rather than its filename.
"""
from pathlib import Path
import sys,cv2,numpy as np
p=Path(sys.argv[1]);q=Path(sys.argv[2]) if len(sys.argv)>2 else None

def load(d):
 c=cv2.imread(str(d/'T_Blades.png'),-1);assert c.shape==(4096,4096,4)
 a=c.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)[:,8:248,8:248]
 flux=(a[:,:,:,3].astype('f')*(2.9/255.))**2
 sx=flux-np.roll(flux,1,1);sy=flux-np.roll(flux,1,2)
 middle=np.mean(flux,axis=(1,2))
 y=np.array([middle.min(),middle.max(),np.mean(flux>8.38),np.sqrt(np.mean(sx*sx+sy*sy)),np.percentile(flux,99),np.mean(flux<.12)])
 print('Flux min/max per frame, ceiling, gradient rms, upper percentile, deep folds',y.round(5))
 return a,y

a,m=load(p)
if q:
 b,n=load(q)
 assert np.array_equal(a[:,:,:,:3],b[:,:,:,:3]),'moving wave field changed'
 assert n[3]>1.14*m[3] and n[4]>1.07*m[4],'no additional line definition'
else:n=m
assert n[0]>.98 and n[1]<1.018 and n[2]<.005 and n[4]>4.79,'underresolved caustic or clipped energy'
