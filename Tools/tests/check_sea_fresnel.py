"""Bound the effective reflectance term. No global, time or pose-dependent grade."""
from pathlib import Path
import sys,json,re,numpy as np
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text());o=next(k for k in m['materials'] if k['name']=='M_WestPass')['blocks'][0]
s=o['code'];sigma=float(re.search(r'float unresolvedSigma=([.\d]+)\*sqrt\(unresolved\);',s)[1])
assert 'effectiveFresnel' in s and 'shadowing' in s,'flat-water reflectance on unresolved waves'
assert 'effectiveFresnel/planeFresnel' in s and '*analyser*shadowing' in s
assert 'Spec=lerp(Spec,lerp(clearSpec,.303,frothing),atSea);' in s
cos=np.linspace(.0005,1.,1024)
for a in [0.,sigma*.5,sigma]:
 plane=.0204+.9796*(1.-cos)**5
 visible=.0204+.9796*(1.-cos)**(5.*np.exp(-2.69*a))/(1.+22.7*a**1.5)
 factor=np.minimum(1,visible/plane)
 assert np.all(np.isfinite(factor)) and factor.min()>.41 and np.min(np.diff(factor))>-.0001
 if a==0:assert abs(factor-1).max()<.0001
 if a==sigma:assert factor[0]<.77 and factor[-1]==1.
 print('sigma, grazing, 12 degrees, overhead',np.round([a,factor[0],factor[213],factor[-1]],4))
