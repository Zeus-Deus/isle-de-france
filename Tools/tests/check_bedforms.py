"""Constrain real lagoon-floor geometry to shallow orbital ripple scales. The
contact mesh must follow the trend while a flat foreshore drains onto the dry beach.
The amplitude is an artistic choice in metric units, not a local bathymetric survey.
"""
from pathlib import Path
import sys,numpy as np
from scipy.signal import detrend
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
p=Path(sys.argv[1]);g=Ground(p)
x=np.linspace(-36.,40.,437)[:,None];a=np.linspace(-5.65,-2.05,361)[None,:];y=coast(x)+a
z=g.height(x,y);step=abs(np.diff(g.a));band=(g.a[1:]<-1.95)&(g.a[1:]>-5.7)
res=z-gaussian_filter1d(z,8.5,axis=1);amp=np.std(res[:,25:-25],axis=1)
s=np.abs(np.fft.rfft(detrend(res,axis=1)*np.hanning(res.shape[1]),axis=1))**2;f=np.fft.rfftfreq(s.shape[1]*2-1,.01);a0=s[:,(f>3.9)&(f<9.5)].sum(1)/np.maximum(1.e-14,s.sum(1));wl=1./f[np.maximum(1,s.argmax(1))]
print('Cross-shore grid cm max, band amplitude mm p5/50/95, spectral fraction, median wavelength cm',round(float(step[band].max())*100,3),np.round(1000*np.percentile(amp,[5,50,95]),3),round(float(np.median(a0)),3),round(float(np.median(wl))*100,2))
assert step[band].max()<.041 and np.median(a0)>.54,'no resolved wave-sorted bottom'
assert .00125<np.median(amp)<.0076 and .11<np.median(wl)<.246 and np.ptp(np.percentile(amp,[5,95]))>.0014,'engraving or no bed relief'
# No unstable overlap or impossibly steep facets in the player-accessible shelf.
assert np.max(np.abs(np.diff(z,axis=1)))<.0092
f=p/'SM_Contact.bin';_,nv,_,_=np.fromfile(f,'<u4',4);v=np.memmap(f,'<f4',mode='r',offset=16,shape=(int(nv),18));x,y,z=v[:,:3].T;edge=y-coast(x);mask=(edge<-.89)&(edge>-5.9)&(abs(x)<45);e=abs(z[mask]-g.height(x[mask],y[mask]))
print('Player steps above bed: P50,95,99 mm',np.round(np.percentile(e,[50,95,99])*1000,3))
assert np.percentile(e,99)<.009 and e.max()<.019,'walking collider does not follow the bottom'
