"""Does shoe displacement leave a moving free-surface wake behind? Test both
geometry and image persistence, with identical existing landing rings, camera,
foot motion, ambient waves and wet clothes. Idle input must emit nothing.
"""
from pathlib import Path
import csv,json,sys,cv2,numpy as np
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m.get('live_waves')==1 and n.get('live_waves')==0,'no dynamic step bath'
assert m['w']==n['w']==1344 and m['frames']==n['frames'] and m['route']==n['route']=='wade'
assert m['immersed']==n['immersed']==1 and m['ripples']==n['ripples'] and m['ripples']>4 and m['wicking']==n['wicking']
assert (p/'footing.csv').read_bytes()==(q/'footing.csv').read_bytes()
r,s=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
assert len(r)==len(s)==m['frames']
assert m['wave_ticks']>300 and m['wave_uploads']>130 and m['wave_uploads']<=m['frames']+m['warm'] and m['wave_clamps']==0
out=[]
for j,(a,b) in enumerate(zip(r,s)):
    for key in 'eyex eyey eyez yaw pitch roll world sun steps'.split():assert a[key]==b[key]
    A,B=[cv2.imread(str(path/f'view_{j:05d}.png'))for path in(p,q)]
    dy=(A.astype('f')-B)@np.float32([.072,.715,.213]);near=dy[347:716,403:938];far=dy[:115]
    out.append([np.mean(abs(near)>9.),np.mean(near>15),np.mean(near<-12),np.mean(abs(far)>10)])
a=np.array(out);print('Silent baseline, walking response, release, upper control',np.round([a[:24,0].max(),np.median(a[50:190,0]),np.median(a[-7:,0]),np.median(a[:,3])],5));print('Height transport ticks / uploads / largest crest cm',m['wave_ticks'],m['wave_uploads'],m['wave_peak_cm'])
assert a[:24,0].max()<.0009 and np.median(a[50:190,0])>.009 and np.median(a[-7:,0])>.001,'lost motion before reaching the settled stance'
assert np.median(a[50:190,1])>.001 and np.median(a[50:190,2])>.001 and np.median(a[:,3])<.0019,'not a localized lens'
assert .4<m['wave_peak_cm']<6.45,'unbounded or invisible radiated crest'
