"""The clipped torch still belongs to the hand, never the camera. Check the wrist during head turns."""
from pathlib import Path
import sys,csv,numpy as np
p=Path(sys.argv[1]);q=list(csv.DictReader((p/'gauge.csv').open()));s=list(csv.DictReader((p/'dive.csv').open()))
assert len(q)==len(s)>30
f=lambda k,r=q:np.asarray([float(t[k])for t in r]);visible=f('power')>.0001
assert np.any(visible) and not np.any((f('right_hold')==0)&visible)
axis=lambda body:np.stack([f(body+'_'+str(i),s)for i in range(9,12)],1)
palm=axis('rpalm')[visible];forearm=axis('rarm')[visible]
angle=np.rad2deg(np.arccos(np.clip((palm*forearm).sum(1),-1,1)))
assert np.max(abs(f('bend')[visible]-angle))<.075
print('Wrist flexion p50/p95/peak',np.round(np.percentile(angle,[50,95,100]),3),'worst frame',np.flatnonzero(visible)[np.argmax(angle)])
assert max(angle)<42.,'reaching for a camera-relative torch around a trailing shoulder'
assert max(f('palm_gap')[visible])<.08 and max(f('light_gap')[visible])<.06
print('Emitter and barrel still gripped during turns and at both waterlines.')
