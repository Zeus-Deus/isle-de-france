"""Quantify repetitive sand: monitor residual periodic contrast in the centre of a probe."""
from pathlib import Path
import numpy as np,sys,cv2

def sample(f):
    im=cv2.imread(str(f),cv2.IMREAD_GRAYSCALE).astype('f')/255.
    a=im[:int(.55*len(im)),:];a=a[:,int(.16*a.shape[1]):int(.84*a.shape[1])]
    h,w=a.shape
    residual=np.clip(a-cv2.GaussianBlur(a,(0,0),sigmaX=23),-.16,.16)
    power=np.abs(np.fft.rfft2(residual*np.outer(np.hanning(h),np.hanning(w))))**2
    ac=np.fft.fftshift(np.fft.irfft2(power,s=residual.shape))
    y,x=np.ogrid[:h,:w];m=np.hypot(y-h//2,x-w//2)
    spec=np.sort(power.flatten())
    return np.array([a.mean(),residual.std(),spec[-12:].sum()/spec.sum(),ac[(m>38)&(m<223)].max()/ac.max()])
p=Path(sys.argv[1]);old=sample(p/'view_00000.png');print('original mean, rms, spectral peaks, secondary corr:',old)
q=Path(sys.argv[2]);assert q.is_dir(),'missing updated sand probe';new=sample(q/'view_00000.png');print('current',new)
assert new[1]>.005 and new[2]<old[2]*.75 and new[3]<old[3]*.90,'overly repetitive surface'
