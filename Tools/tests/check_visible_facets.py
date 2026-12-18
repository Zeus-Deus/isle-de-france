"""Validate the far-water masking approximation in the emitted graph.
An unbiased normal field is not an unbiased sample of *visible* facets.
Weight a fine Gaussian slope grid by projected area facing the eye. Test the
conditional mean over angles; a constant bias towards the sun must fail.
"""
from pathlib import Path
import sys,json,re,numpy as np
m=json.loads((Path(sys.argv[1])/'manifest.json').read_text())
code=next(k for k in m['materials'] if k['name']=='M_WestPass')['blocks'][0]['code']
sig=re.search(r'float unresolvedSigma=([.\d]+)\*sqrt\(unresolved\);',code)
assert sig,'missing unresolved facet energy'
s=float(sig[1]);assert .052<s<.125
assert 'relief+=inRay.xy*variance*rsqrt(inRay.z*inRay.z+.65*variance);' in code
assert 'float variance=unresolvedSigma*unresolvedSigma;' in code
q=np.linspace(-7.,7.,10001);w=np.exp(-q*q*.5);worst=0.
for angle in (.5,1.5,2.,4.,5.,8.,12.,16.,24.,32.,60.,85.,89.99):
 c=np.sin(np.deg2rad(angle));b=np.cos(np.deg2rad(angle))
 for scale in (.05,.5,1.):
  x=s*q*np.sqrt(scale);weight=w*np.maximum(c+x*b,0.)
  mean=np.average(x,weights=weight);approx=b*s*s*scale/np.sqrt(c*c+.65*s*s*scale)
  worst=max(worst,abs(mean-approx));assert 0<=approx<1.26*s
print('Visible slope study, max error in degrees',round(np.rad2deg(worst),3))
assert worst<.014
