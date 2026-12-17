"""A moving water patch should react to the rim, but not encircle it with
white paint. Use real viewport pixels and an independently captured baseline.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='basalt' and m['w']==n['w']==1344 and m['frames']==n['frames']==151
assert m['live_sky']==n['live_sky']==1 and m['beach_foam']==n['beach_foam']==1
poses=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)];assert len(poses[0])==len(poses[1])==151
assert all(i[k]==j[k]for i,j in zip(*poses) for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
traces=[]
for i in range(0,m['frames'],2):
 a,b=[cv2.imread(str(path/f'view_{i:05d}.png')).astype('f')for path in(p,q)]
 # Opaque, nearly neutral, dark stone clusters, separated from both sun
 # sparkle and the air cap. Ignore tiny isolated shadows in the sand.
 rock=((a.mean(2)<57.)&(np.ptp(a,axis=2)<43.)).astype('u1');rock[:115]=0
 rock=cv2.morphologyEx(rock,cv2.MORPH_OPEN,np.ones((9,9),'u1'))
 edge=(cv2.dilate(rock,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(73,73)))>0)&(rock==0)
 inc=(b-a)@np.float32([.072,.715,.213]);crest=(inc>16)&(b.min(2)>154)&(np.ptp(b,axis=2)<44)
 traces.append([np.mean(crest[edge]),np.mean((inc>25)[edge]),np.mean(crest),np.mean(abs(inc[:75])>7),np.mean(b.min(2)>249)])
v=np.array(traces);print('New air by rock / rim lift / whole / upper ctrl / clipped',np.round(np.percentile(v,[5,50,95],axis=0),5));assert .002<np.percentile(v[:,0],95)<.21 and np.ptp(v[:,0])>.002,'rim missing, static or a billboard'
assert np.median(v[:,3])<.007 and np.median(v[:,4])<.024 and np.median(v[:,2])<.076,'unrelated light change, slab or lost sky'
