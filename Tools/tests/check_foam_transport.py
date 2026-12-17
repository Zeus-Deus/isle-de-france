"""For a moving water surface compare delivered frames with the same material
minus its local air cap. Bright sand and the sun image are not bubbles.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
on,off=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(on,off)]
assert m.get('beach_foam')==1 and n.get('beach_foam')==0, 'missing isolated air-cap control'
assert m['route']==n['route']=='wash' and m['w']==n['w']==1344 and m['h']==n['h']==756 and m['frames']==n['frames']==171
rows=[list(csv.DictReader((f/'route.csv').open())) for f in (on,off)]
assert len(rows[0])==len(rows[1])==171 and all(i[k]==j[k]for i,j in zip(*rows) for k in 'eyex eyey eyez yaw pitch roll world sun sun_lux'.split())
result=[]
for i in range(0,m['frames'],3):
 c,t=[cv2.imread(str(p/f'view_{i:05d}.png')).astype('f') for p in (on,off)]
 delta=(c-t)@np.array([.072,.715,.213],dtype='f');roi=np.s_[162:640,760:1240];w=(delta[roi]>19)&(c[roi].min(2)>154)&(np.ptp(c[roi],axis=2)<35)
 v=cv2.morphologyEx(w.astype('u1'),cv2.MORPH_OPEN,np.ones((2,2),'u1'));s=cv2.connectedComponentsWithStats(v,8)[2][1:];z=s[:,4];chip=(z>=4)&(z<124)
 result.append([w.mean(),chip.sum(),z[chip].sum()/max(1,z.sum()),max(z,default=0),np.median(abs(delta[634:746,18:568])),np.percentile(c[100:626,490:647].min(2),92)])
q,a,b=np.percentile(result,[10,50,90],axis=0);print('Air only: coverage, islands, area share, largest foam piece, dry control, solar glint',np.round([q,a,b],4))
assert a[0]>.005 and b[0]<.16 and b[0]>2.0*q[0], 'air film absent, frozen or a blanket'
assert a[1]>=35 and a[2]>.37 and a[3]<1700,'coalescing into long ribbons'
assert b[4]<3 and a[5]>211,'dry ground changed or glints lost'
