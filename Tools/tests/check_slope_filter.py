"""Do not propagate resolved gravity waves as intact short wind ripples.
Measure actual variance lost to box filtering in the dominant slope tile.
"""
from pathlib import Path
import sys,json,re,numpy as np
from PIL import Image
survey,base=map(Path,sys.argv[1:]);m=json.loads((survey/'manifest.json').read_text());o=next(k for k in m['materials'] if k['name']=='M_WestPass')['blocks'][0]
s=o['code'];u=re.search(r'float shortLoss=1\.-rcp\(1\.\+pow\(max\(1\.e-6,fetched\)\*([.\d]+),([.\d]+)\)\);',s)
a=np.asarray(Image.open(base/(o['inputs']['Rafts']+'.png')))[...,:2].astype(float)/255.
energy=lambda x:np.mean(x.var((0,1)))
full=energy(a);rows=[]
while len(a)>1:
 w=1./(.0093*len(a));loss=1-energy(a)/full
 pred=1-1/(1+(w*w*float(u[1]))**float(u[2])) if u else 1-2**(-(.147*.108**2+.00149)*w*w)
 rows.append((w,loss,pred));a=a.reshape(len(a)//2,2,len(a)//2,2,2).mean((1,3))
x,l,p=np.array(rows).T;error=abs(l-p)
print('RMS slope, largest lost-variance mismatch, at footprint (m)',np.round([np.sqrt(full)*.176,error.max(),x[error.argmax()]],4))
assert error.max()<.09,'unresolved capillaries counted as resolved swell'
assert 'float unresolved=max(1.e-6,lerp(longLoss,shortLoss,' in s
assert 'float unresolvedSigma=' in s and 'sqrt(unresolved)' in s
