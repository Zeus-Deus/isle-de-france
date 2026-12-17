"""One frame of the sea horizon is a useful shape witness; the
*motion* of breaking wave patches is a separate cadence and contrast test.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['w']==1920 and m['route']=='line' and m['frames']>=4*m['rate']
poses=list(csv.DictReader((p/'route.csv').open()));assert len(set((a['eyex'],a['eyey'],a['yaw'])for a in poses))==1
v=[];fields=[]
for j in range(0,m['frames'],2):
 c=cv2.imread(str(p/f'view_{j:05d}.png'))[533:562,232:1181,::-1].astype('f');y=c@np.float32([.213,.715,.072]);h=np.argmin(np.diff(y.mean(1)))+1;assert 1<=h<=15
 ocean=c[h:h+5];foam=y[h+4:h+14];peak=foam.max(0);fields.append(peak);groups=cv2.connectedComponentsWithStats((peak>178).astype('u1').reshape(1,-1),8)[2][1:,2]
 v.append([np.mean(ocean[:,:,2]-ocean[:,:,0]),np.median(ocean),np.mean(peak>178.),np.sum(groups>2),max(groups,default=0),np.percentile(foam,97)-np.median(ocean)])
percentiles=np.percentile(v,[5,50,95],axis=0);p05,med,p95=percentiles;temporal=np.median(np.std(fields,axis=0));print('blue/y, white, coherent patches, longest, contrast, movement',percentiles.round(3),temporal)
assert med[0]>12 and med[1]<155 and p05[2]>.01 and p95[2]<.76 and med[3]>15 and p95[4]<180 and med[5]>42,'weak or unbroken white seam'
assert temporal>9.2 and p95[2]-p05[2]>.026,'not enough crest motion'
