"""The horizon must not behave like a sheet of rough metal. In UE's
long-tailed isotropic GGX a >= four-sigma slope is still a common mirror.
Bound the extra direct sunlight without dimming the surrounding sky or
using a screen mask. All slopes here are relative to the resolved normal.
"""
from pathlib import Path
import sys,json,numpy as np
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text());o=next(k for k in m['materials'] if k['name']=='M_WestPass')['blocks'][0]
s=o['code']; assert 'Incidence' in o['inputs']
for variance in [.079**2,.06**2]:
 slope=np.linspace(0,1.8,18001);m2=slope*slope;v=variance+.12**4;alphaSq=variance*.37+.12**4
 ggx=alphaSq/np.pi/(m2+alphaSq)**2
 gaussian=np.exp(-.5*m2/v)/(2*np.pi*v)
 solar=ggx/(ggx+.024)
 weight=1-solar*(1-np.minimum(gaussian/ggx,1.)) if 'solarShare' in s else np.ones_like(slope)
 assert np.min(weight)>0. and np.max(weight)<=1 and weight[-1]>.99
 reduced=weight*ggx;assert np.max(np.diff(reduced))<.00001
 effect=[round(float(weight[np.searchsorted(slope,k*np.sqrt(v))]),3) for k in (0,1.5,4,20)]
 print('Residual specular gain at 0, 1.5, 4 and 20 sigma',effect)
 assert effect[2]<.57 and effect[-1]>.98,'GGX tails still clipping the sides of the sun track'
 assert .14<effect[0]<.53 and effect[1]>.96
assert 'dot(wh,Nrm)' in s and 'slopeDensity' in s and 'solarShare' in s and 'glint' in s
