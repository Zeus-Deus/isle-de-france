"""A guiding rail grip has to precede the big pull, not flash on between steps."""
from pathlib import Path
import sys, csv, json, numpy as np
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'launch.csv').open()));fps=json.loads((p/'take.json').read_text())['rate']
fld=lambda k:np.array([float(i[k])for i in q]);ladder=np.array([i['phase']=='boarding' for i in q]);t=fld('tread');grasp=fld('grip');arm=ladder&(grasp>=1)
print('Visible arms treads',min(t[arm]),max(t[arm]),'total seconds',arm.sum()/fps)
assert min(t[arm])<.24 and max(t[arm])>4.9,'reaches after first step or releases both hands early'
assert np.min(grasp[ladder&(t>.36)&(t<4.2)])>=1,'disappearing between treads'
assert 'left_rail' in q[0] and 'right_rail' in q[0]
a=fld('left_rail')>0;b=fld('right_rail')>0;both=a&b
assert np.min(t[a|b])<1.6 and np.max(t[both])>3.9 and (a^b).sum()>=fps*.24,'no one-handed support transition'
assert np.max(fld('span')[ladder])<59.8 and min(fld('head')[arm])>13.9
assert np.all(fld('bar_gap')[a|b]<.03)
print('One-handed and two-handed load, rail position error',max(fld('bar_gap')[a|b]))
