"""The switch state alone isn't the light delivered to the arm's-length target."""
from pathlib import Path
import sys,csv,json,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
assert m['route']=='tideline' and m['hw_lumen']
read=lambda k:list(csv.DictReader((p/(k+'.csv')).open()))
q,g=map(read,('gate','gauge'))
assert len(q)==len(g)==m['frames'] and all(i==int(a['frame'])==int(b['frame']) for i,(a,b) in enumerate(zip(q,g)))
val=lambda key,rows=q:np.asarray([float(i[key]) for i in rows])
load=val('light')>.99;street=load&(val('inside')>.5)&(val('x')>8.5);ocean=load&(val('inside')==0)&(val('x')< -9.)
output=val('lumens',g);power=val('power',g)
print('Peak in shelter / bright ocean lm',output[street].max(),output[ocean].max())
assert street.sum()>20.*fps and ocean.sum()>6.*fps
assert np.max(output[street])<365 and np.min(output[street])>60, 'search intensity bleaching the enclosed court'
assert np.min(output[ocean])>2100 and np.max(output[ocean])<2150
assert np.max(np.abs(power*2140-output))<.002
assert np.all(val('beam_on',g)[load]==1) and np.min(val('right_hold',g)[load])==1
cone=val('half_angle',g);core=val('core_angle',g)
assert np.allclose(cone[ocean],6.) and np.allclose(core[load],3.2)
assert 12.<=min(cone[street])<=max(cone[street])<=18.
cd=output[street]/(np.pi*2*(1.-np.cos(np.deg2rad(cone[street]))))
assert cd.max()<1800. and cd.min()>200.
steady=load[:-1]&load[1:];assert max(abs(np.diff(cone))[steady])*fps<4.
assert max(abs(np.diff(output))[steady])*fps<860.
print('Broader pocket of light, without a second source; inspect the actual stone, held clay and wrist.')
