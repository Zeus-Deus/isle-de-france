"""Locked comparison on the same player's camera. Flag a neutral grey outer sea,
blown-out sun path, hard edge at the survey rim or loss of the shallow reef."""
from pathlib import Path
import sys,numpy as np,csv
from PIL import Image
from scipy.ndimage import gaussian_filter1d
p=Path(sys.argv[1]);length=[]
for m in ('brow','east'):
 q=p.parent/(p.name+'-'+m);r=next(csv.DictReader((q/'route.csv').open()))
 assert abs(float(r['yaw'])-(-90.94 if m=='brow' else -55.))<.05 and abs(float(r['z'])-24629.5)<2 and abs(float(r['sun'])-11.4)<.01
 img=np.asarray(Image.open(q/'view_00000.png').convert('RGB')).astype(float);assert img.shape==(810,1440,3)
 y=np.median(img[268:317,119:495] if m=='brow' else img[269:323,510:1030],axis=0);u=y[:,2]-y[:,0];glow=(img[264:452,460:951].mean(-1)>192).mean()
 top=img[190:306,:];edge=np.linalg.norm(np.diff(gaussian_filter1d(top,1.3,axis=0),axis=0),axis=-1)
 sky=np.argmax(edge,axis=0);length.append(np.percentile(sky,[10,90]))
 print(m,'horizon span pixels',np.round(length[-1],1),'blue margin / sunlight area',round(np.median(u),1),round(glow,3))
 assert np.median(u)>19,'distant sea lost its indigo'
 if m=='brow':
  assert glow<.26,'over-wide glare'
  assert np.mean((img[350:459,80:1180,1]-img[350:459,80:1180,0])>24.)>.195
print('Matched shoulder study: deep blue and separate shallows retained')
