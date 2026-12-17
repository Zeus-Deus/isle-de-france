"""Fixed camera, different *light transport*, before exposure and tone mapping.
Require a broad, softly broken shadow across part of the west wall; sunlight
must still reach the white beach and not disappear from the whole mountain."""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='back' and m['w']==n['w']==1920 and m['working_hdr'] and n['working_hdr']
r=[next(csv.DictReader((x/'route.csv').open()))for x in (p,q)]
for k in ('eyex','eyey','eyez','yaw','pitch','world','sun'):assert abs(float(r[0][k])-float(r[1][k]))<.01
x,y=[scene(d)[0]@np.array([.213,.715,.072],dtype='f')for d in(p,q)]
a=np.s_[203:392,835:1121];b=np.s_[837:1010,570:1216];ratio=(y+1)/(x+1);v=cv2.GaussianBlur(np.clip(ratio[a],0,1.3),(0,0),3.7);print('Tower light ratio 5/25/50/90:',np.percentile(v,[5,25,50,90]).round(4),'area in shade',np.mean(v<.72),'sand',np.percentile(ratio[b],[10,50,90]).round(3))
assert .08<np.mean(v<.72)<.56 and np.percentile(v,90)>.91,'no distinct sun and shade regions'
assert abs(np.median(ratio[b])-1.)<.061 and np.mean(ratio[b]<.75)<.075,'shore under a blanket'
assert m.get('cloud_light',0)==0 and n.get('cloud_light')==1
