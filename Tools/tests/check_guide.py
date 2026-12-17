"""The player must be able to take the demonstrated 42 s walk in the game as well.
Match the director's trajectory to a genuine key event for the whole tour."""
from pathlib import Path
import sys,json,csv,numpy as np
ref,test=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (ref,test)];assert m['route']=='ramble' and n['route']=='guide','no P-key guided run'
assert n['rate']==m['rate']
r,g=[list(csv.DictReader((p/'route.csv').open())) for p in (ref,test)];assert len(g)>len(r)>40*m['rate']
# InputKey queues the press during the pawn tick. JustPressed is consumed on the next
# controller update, exactly as with the independently tested G-key lighting switch.
assert g[0]['key']=='P' and g[0]['tour']=='0' and g[1]['tour']=='1' and g[-1]['tour']=='0' and all(v['tour']=='1' for v in g[1:1+int(41*m['rate'])]);assert all(row['driver']=='input' for row in g)
def path(rows):return np.array([[float(r[k]) for k in ('x','y','z','yaw','pitch')] for r in rows])
diff=np.abs(path(g[1:1+len(r)])-path(r));print('Maximum position and angular departure from walkthrough',diff.max(0))
assert diff[:,:3].max()<2. and diff[:,3:].max()<1.
assert max(np.linalg.norm(np.diff(path(g)[-5:,:3],axis=0),axis=1))<.2
print('P-key tour covers the published path and releases control.')
