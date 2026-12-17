"""Verifies two local time windows can reset without creating a fixed
pulsing band. Use actual pairwise motion in real-time game frames, replacing
only the air layer. Sample all crossings of the half-window during the take.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['beach_foam']==1 and n['beach_foam']==0 and m['w']==n['w']==1344 and m['frames']==n['frames']==171
rows=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)];assert len(rows[0])==len(rows[1])==171
assert all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
energy=[];series=[]
for j in range(171):
 c,t=[cv2.imread(str(path/f'view_{j:05d}.png'))[162:640,760:1240].astype('f') for path in(p,q)]
 u=np.maximum(0,(c-t)@np.float32([.072,.715,.213]));g=cv2.resize(u,(98,88),interpolation=cv2.INTER_AREA);energy.append(np.mean(g));series.append(g)
s=np.array(series);slope=np.mean(abs(np.diff(s,axis=0)),axis=(1,2))/(np.maximum(.5,np.convolve(energy,[.5,.5],mode='valid')));t=np.array([float(i['world'])for i in rows[0]])
reset=np.diff(np.floor(t/.375))>0;print('On/off reset relative temporal change p50/90 and 95, mean delta range',np.round([*np.percentile(slope[reset],[50,90]),*np.percentile(slope[~reset],[50,95]),min(energy),max(energy)],3));assert reset.sum()>=12
assert np.max(energy)>.6 and np.ptp(energy)>.42 and np.median(slope[reset])<np.median(slope[~reset])*1.34 and np.percentile(slope[reset],90)<1.17*np.percentile(slope[~reset],95),'pulsing or no moving air layer'
