"""Admit actual 3D motion and capture efficiency; don't count repeated browser polls."""
from pathlib import Path
import sys,statistics,math,json
q=json.loads((Path(sys.argv[1])/'measure.json').read_text());seq=q['timing'];dt=[b[0]-a[0]for a,b in zip(seq,seq[1:])];assert len(dt)>12
fps=1000/statistics.mean(dt);p95=sorted(dt)[math.ceil(.95*len(dt))-1];worst=max(dt)
print('Distinct browser updates',len(seq),'rate',round(fps,2),'p95/worst ms',round(p95,2),round(worst,2))
assert all(b[1]>a[1] for a,b in zip(seq,seq[1:]))
assert abs(q['mouse']['yaw']-q['orig']['yaw'])>15 and q['feet']['pitch']< -75 and q['crouch']['eye_height']<115
assert q['wall']['gi'] and not q['off']['gi'] and q['last']['sound'] and q['reset']['self']==q['orig']['self']
assert fps>18 and p95<129 and worst<250,'jerky first-person turn'
