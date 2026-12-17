"""Personal trail, toe-off and wading need independent observations; compare
world poses between the paired takes and temper first-frame lighting noise."""
from pathlib import Path
import sys,cv2,numpy as np,json,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert 'ripples' in m and 'body' in m and 'prints' in m,'missing landing counters'
rows=list(csv.DictReader((p/'route.csv').open()));legs=list(csv.DictReader((p/'footing.csv').open()));hits=[]
for j in range(1,len(rows)):
 if int(rows[j]['steps'])>int(rows[j-1]['steps']):
  landing=[leg for leg in range(2) if float(legs[2*j-2+leg]['swing'])>0 and float(legs[2*j+leg]['swing'])==0];assert len(landing)==1
  a=legs[2*j+landing[0]];hits.append((j,float(a['z'])))
print('Landings, water, sand',len(hits),m['ripples'],m['prints']);assert m['ripples']==sum(int(q[1]<10) for q in hits)
if m['route']=='ramble':assert m['ripples']>=5 and m['prints']>=10
if m['route']=='wade':assert m['ripples']>=5 and m['prints']==0 and all(q[1]<5 for q in hits)
