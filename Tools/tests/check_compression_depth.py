"""The near film has less space for lenses to cross. Test a transect of
moving waves at four representative distances using the actual shader
constants and phase velocities. Keep this separate from rendered-image QA.
"""
from pathlib import Path
import sys,hashlib,json,numpy as np,re
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q['blocks'][0]['code'] for q in plan['materials']};s=mats['M_Calcite']
assert 'beamOverlap*=' in s and 'foldArrival' in s and 'convergence' in s,'no propagation length or incident slope'
assert 'longFlux*bankFlux,beamOverlap' in s and 'dot(shortDeriv,bearingB)' in s and 'beamOverlap' not in mats['M_IndianOcean']
assert 'float convergence=smoothstep(' in s and 'prismDepth' in s.split('float convergence=')[1].split(';')[0]
def sel(a):return np.fromstring(a,sep=',')
base=float(re.search(r'float beamOverlap=([.0-9]+)\*bankMix;',s)[1]);lo,hi=sel(re.search(r'convergence=smoothstep\(([.0-9,]+),prismDepth\)',s)[1]);a,b=sel(re.search(r'beamOverlap\*=lerp\(([.0-9,]+),convergence',s)[1]);c,d=sel(re.search(r'convergence\)\*lerp\(([.0-9,]+),foldArrival',s)[1])
assert .08<lo<.24<hi<.54 and .2<a<.72 and .84<b<1.17
# Across the footprint the incoming derivative changes sign. Measure the
# envelope independently from the spatial pattern of the optical fields.
q=np.clip((np.array([.096,.18,.259,.53])-lo)/(hi-lo),0.,1.);q=q*q*(3.-2.*q);r=base*(a+(b-a)*q)[:,None]*np.linspace(c,d,201)
print('Crossing fraction by depth: min, mean, max',np.c_[r.min(1),r.mean(1),r.max(1)].round(5));assert .14<r[0].mean()<.27 and r[-1].mean()/r[0].mean()>1.55 and np.ptp(r[-1])>.10 and r.max()<.55
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert scan['materials']['M_Calcite']['shader_digests'][0].lower()==hashlib.md5(s.encode('ascii')).hexdigest()
