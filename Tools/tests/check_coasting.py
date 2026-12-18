"""Real helm rehearsal: verify mounted hardware, entry, fit and continuity by measured frame."""
from pathlib import Path
import csv,sys,json
import numpy as np
p=Path(sys.argv[1]);info=json.loads((p/'take.json').read_text());rate=info['rate']
assert info['route']=='coasting' and info['frames']>=828 and info['pending']==0
walk=list(csv.DictReader((p/'route.csv').open()));log=list(csv.DictReader((p/'launch.csv').open()));assert len(walk)==len(log)==info['frames']
def field(name,data=log):return np.array([float(r[name])for r in data])
seq=[]
for i,r in enumerate(log):
 assert int(r['frame'])==i and walk[i]['driver']=='input' and int(walk[i]['pending'])==0
 if not seq or seq[-1][0]!=r['phase']:seq.append((r['phase'],i))
print('transitions',seq,flush=True)
assert [s[0]for s in seq][:5]==['foot','boarding','deck','start','helm']
a,b,c,d=[k for s,k in seq[1:5]]; eye=np.stack([field('eye'+axis,walk)for axis in 'xyz'],1)
peak=np.max(np.linalg.norm(np.diff(eye[:d],axis=0),axis=1))*rate
print('peak eye',peak,'cm/s, lever and shoulder reach',field('grip').max(),field('span').max(),'head to sleeve',field('head').min())
assert field('tread')[a:b].max()>9.8 and field('grip')[a:b].max()==2 and field('grip')[d:].max()==1
assert np.max(field('span'))<60. and field('head').min()>13.9 and peak<239.
assert field('lid')[b:c].max()>.999 and field('dial')[b:c].max()>.999 and field('dial')[c]==0 and field('bearing')[c]==1
assert np.max(field('latch')[field('lid')>.001])==1 and field('latch')[field('lid')>.001].min()>.999
assert np.all(field('speed')[:d]==0) and field('fold')[d:].min()>.999 and np.max(field('contact'))==0
assert field('clear').min()>.018 and np.max(field('revs'))>900
assert np.any(field('auto')>.5) and np.max(field('distance'))>1.0 and field('wash').max()>.003
assert np.all(np.isfinite(eye)) and np.ptp(eye[:d,2])>84 and np.min(field('gas'))>=-1
print('last hull at',field('x')[-1],field('y')[-1], 'm, passage',field('distance')[-1], 'wake',field('wash').max(),'clearance',field('clear').min(),'m')
