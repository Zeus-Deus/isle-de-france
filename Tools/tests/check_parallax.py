"""Ankle-deep look along the bed. The optical path through the water grows
continuously. Do not let a refracted sample from the far lagoon leak onto the
inshore slope. Measure several moments against the authentic seabed-only pass.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='water' and m['w']==n['w']==1344 and m['working_hdr'] and n['working_hdr'] and m['frames']==n['frames']>=65
tracks=[list(csv.DictReader((s/'route.csv').open())) for s in (p,q)]
assert len(tracks[0])==len(tracks[1])==m['frames']
for row,ctrl in zip(*tracks):assert all(row[k]==ctrl[k] for k in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'))
weights=np.array([.213,.715,.072],dtype='f');values=[];near=[]
for j in range(0,m['frames'],4):
 rgb=[scene(s,j)[0] for s in (p,q)];y,z=[a@weights for a in rgb];v=rgb[0]
 a=np.s_[328:469,564:1198];b=np.s_[534:632,564:1198];c=np.s_[131:246,564:1198]
 ratio=(y+1.)/(z+1.);yrow=np.median(np.clip(ratio[305:627,563:1199],0,1.3),axis=1);smooth=np.convolve(yrow,np.ones(12)/12,'valid');peak=np.max(smooth[41:]-smooth[:-41])
 # The near window excludes the right-hand sun trail and remains underwater.
 cols=np.median(v[c],axis=(0,1));pix=cv2.imread(str(p/f'view_{j:05d}.png')).astype('f')
 tone=pix[a][:,:,1];local=cv2.GaussianBlur(tone,(0,0),1.2)-cv2.GaussianBlur(tone,(0,0),9.2)
 values.append([np.median(ratio[a]),np.median(ratio[b]),peak,cols[1]/cols[0],local.std()]);near.append(cv2.resize(tone,(141,42)))
vals=np.array(values);lo,hi,edge,chroma,detail=np.median(vals,0);temporal=np.median(np.std(near,0));print('Mid / near Y vs open bed, 41px jump, offshore G/R, surface detail, temporal change',np.round([lo,hi,edge,chroma,detail,temporal],4))
assert .57<lo<1.10 and .73<hi<1.22 and edge<.227, 'opaque stripe or false far refraction over shallows'
assert 1.33<chroma<3.0 and detail>3.1 and temporal>4.,'lost turquoise, texture or movement'
