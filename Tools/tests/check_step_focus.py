"""Focus is a second optical path: only water already deformed by the
walking source, not a random dye mask over the viewport or a brighter shoe.
Limit new differences to the part of the seabed reached by moving water.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1344 and m['frames']==n['frames'] and m['route']==n['route']=='wade'
assert m.get('step_light')==1 and n.get('step_light')==0,'no directional step light control'
assert m['live_waves']==n['live_waves']==m['focus_light']==n['focus_light']==1
assert m['wave_ticks']==n['wave_ticks'] and m['wave_uploads']==n['wave_uploads'] and m['wave_clamps']==n['wave_clamps']==0
assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
r,s=[list(csv.DictReader((d/'route.csv').open()))for d in(p,q)];effects=[]
for j,(a,b) in enumerate(zip(r,s)):
    for key in 'eyex eyey eyez yaw pitch roll world sun steps'.split():assert a[key]==b[key]
    A,B=[cv2.imread(str(path/f'view_{j:05d}.png'))for path in(p,q)];delta=(A.astype('f')-B)@np.float32([.072,.715,.213]);near=delta[340:700,389:958];outer=delta[:114]
    effects.append([np.mean(abs(near)>8.),np.mean(near>8.),np.mean(near<-8.),np.mean(abs(outer)>8.),np.mean(near)])
a=np.array(effects);central=np.median(a[51:182],axis=0); print('Wading, lit and dark side of distortion, far, signed mean',central.round(5),'still',a[:24,0].max().round(5))
assert central[0]>.008 and np.min(central[1:3])>.001 and central[3]<.002,'no local redistribution of sunlight'
assert np.abs(central[4])<2.1 and a[:24,0].max()<.0003,'global grade or phantom waves'
