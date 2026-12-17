"""Evaluate middle slope envelope analytically at 0.85 m depth and peak
swell. A short packet must not lift the entire shoreline or the deep sea."""
from pathlib import Path
import sys,numpy as np,re,json
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());q=next(m for m in plan['materials']if m['name']=='M_IndianOcean')['blocks'][0]['code']
assert '// Short oblique trains.' in q,'no travelling wind waves outside the inner swash'
code=q.split('// Short oblique trains.')[1].split('// End oblique trains.')[0]
def triple(raw):return np.array([float(i.strip())for i in raw.split(',')])
def vector(name):return triple(re.search(r'float3 '+name+r'=float3\((.*?)\)',code)[1])
for first,second,angles,heights in [('bearingA','bearingB','windAngles','tradeSet'),('swellE','swellN','lowPhase','lowAmplitude')]:
 a,b=map(vector,(first,second));k=np.hypot(a,b);omega=triple(re.search(r'float3 '+angles+r'=.*-float3\((.*?)\)\*Clock;',code)[1]);target=np.sqrt(9.81*k*np.tanh(k*.85));heights=vector(heights)
 print('nondimensional steepness, dispersion error',np.round(heights*k,4),np.max(abs(omega-target)))
 assert np.max(abs(omega-target))<.0001 and .021<(heights*k).max()<.092 and np.sum(heights)<.10
assert 'tradeOpening=smoothstep(' in code and 'packetDepth' in code and 'smoothstep(102.,241.,-edge)' in code
