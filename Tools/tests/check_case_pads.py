"""No invisible reach: a finger must meet the real, moving catch through release and closure."""
from pathlib import Path
import json,numpy as np,csv,sys
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'launch.csv').open()));assert 'left_pad' in q[0], 'no registered thumb/pad paths on the case'
f=lambda k:np.asarray([float(r[k])for r in q]);t=f('reading');opening=np.diff(t,prepend=0)>0
for side in ('left','right'):
 angle=f(side+'_tab');active=(angle>0)&(angle<1.);contact=f(side+'_pad')[active]
 assert angle.max()==1. and angle[0]==angle[-1]==0. and max(abs(np.diff(angle)))<.34
 assert min(opening[active])==0 and max(opening[active])==1 and len(contact)>9
 print(side,'moving latch contact cm (min, median, max)',np.percentile(contact,[0,50,100]))
 assert np.min(contact)>-.45 and np.max(contact)<.55 and max(f('span')[active])<59.91
 assert np.max(f('lid')[active])<.001 and min(f('grip')[active])>=1
print('Both moving tongues registered on draw and reseat. Check actual finger silhouettes as well.')
