"""The grip must take the bag before any other equipment appears. Measure the
first-person hand, not a projected rotation on a floating handle. The recorded
hand centre and actuator travel are in world cm and local cm respectively."""
from pathlib import Path
import sys,numpy as np,csv,json
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'wing.csv').open()));hz=int(meta['rate'])
assert 'pickup' in q[0] and 'port' in q[0],'no hand-off from the packed sail'
x=lambda k:np.array([float(r[k])for r in q]);bag=x('bag');pickup=x('pickup');down=x('sail')
held=pickup>0;assert held.sum()>.34*hz and np.all(bag[held]) and not down[held].any()
assert np.max(x('saddle')[held])<.17 and np.max(x('reach')[held])<60.2
assert np.ptp(x('pack_z')[held])>19. and np.ptp(x('pack_y')[held])>16.
assert not np.any(np.diff(bag)>0) and np.where(held)[0][-1]+1==np.where(bag==0)[0][0]
assert np.min(x('occlusion')[held][-2:])>.1,'bundle still in central view at stow'
f=np.array([r['phase']=='free'for r in q]);assert f.sum()>8*hz and min(x('port')[f].min(),x('starboard')[f].min())>=0.
if len(q)/hz>=27:
    manual=(x('assisted')==0)&f
    assert manual.sum()>.85*hz and np.max(x('starboard')[manual]-x('port')[manual])>6.
    assert np.any(x('assisted')[np.where(manual)[0][-1]+1:])
for key in ('port','starboard'):
    assert np.max(np.abs(np.diff(x(key)[f])))*hz<80.
print('Loaded carry frames',held.sum(),'pack lift cm',round(float(np.ptp(x('pack_z')[held])),2),'peak grip err mm',round(float(np.max(x('saddle')[held]))*10.,3),'brake excursion cm',[(k,round(float(x(k)[f].max()),2))for k in ('port','starboard')])
