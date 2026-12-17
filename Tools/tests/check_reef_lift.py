"""Limit solar and wind inputs to an actual physical loop at the fixed
heading. Score vertical and horizontal changes of discontinuous warm flashes
without fitting the camera position. No fake run-up on deep underwater axes.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['w']==1920 and m['route']=='line' and m['frames']>=4*m['rate']
v=[];ids=[]
for j in range(0,m['frames'],2):
 c=cv2.imread(str(p/f'view_{j:05d}.png'))[533:562,232:1181,::-1].astype('f');y=c@np.float32([.213,.715,.072]);h=np.argmin(np.diff(y.mean(1)))+1
 ocean=c[h:h+5];foam=y[h+4:h+14];peak=foam.max(0);v.append([np.mean(ocean[:,:,2]-ocean[:,:,0]),np.median(ocean),np.mean(peak>178.),np.mean(foam>240.)]);ids.append(np.argmax(foam,axis=0))
w=np.array(ids);print('Moving peak vertical SD per column p10/50/90 and median blue, Y, white, clipped',np.round(np.percentile(np.std(w,axis=0),[10,50,90]),3),np.round(np.median(v,axis=0),3));assert np.median(np.std(w,axis=0))>.41 and np.median(v,axis=0)[0]>14 and np.median(v,axis=0)[3]<.02
