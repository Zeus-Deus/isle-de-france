"""A distant swell must not paint regularly spaced lines across the sky margin.
Inspect oblique high views at a common solar angle; remove only low-frequency
colour gradients. A few glints are fine; narrowband combs across rows are not.
"""
from pathlib import Path
import sys,csv,numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
prefix=Path(sys.argv[1]);checks=[]
for m,x in [('brow',915),('east',398)]:
 p=prefix.with_name(prefix.name+'-'+m);q=next(csv.DictReader((p/'route.csv').open()))
 assert int(q['pending'])==0 and abs(float(q['sun'])-11.4)<.02 and abs(float(q['eyez'])-24788.)<3.
 im=np.asarray(Image.open(p/'view_00000.png').convert('RGB')).astype(float);assert im.shape==(810,1440,3)
 y=im[247:326,x:x+490].mean(2);h=(y-gaussian_filter(y,(1.6,6)))[18:48];amp=abs(np.fft.rfft(h,axis=1))[:,5:]**2
 peak=amp.max(1)/np.maximum(.001,amp.sum(1));energy=np.median(h.std(1))
 print(m,'ridge power median / p90, RMS',round(np.median(peak),3),round(np.percentile(peak,90),3),round(energy,3))
 checks.append(np.median(peak)<.091 and np.percentile(peak,90)<.18 and .35<energy<3.4)
assert all(checks),'offshore moire, or no remaining ripple detail'
