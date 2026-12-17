"""Check submerged/partly filled toes as physical contact patches, not
contrast in an arbitrary screen rectangle. Measure the world-aligned field at
all retained steps. Toe pads must be distinct from the filled interspaces.
"""
from pathlib import Path
import sys,numpy as np,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import old_tracks
p=Path(sys.argv[1]);img=cv2.imread(str(p/'T_Footfalls.png'),-1)
assert img.shape==(2048,8192,4)
land=np.array([[.110,-.032],[.112,-.008],[.105,.011],[.097,.029],[.088,.044]],'f')
gaps=.5*(land[1:]+land[:-1]);anchors=np.concatenate([land,gaps,[[.048,.0],[-.086,0.],[-.022,-.025],[-.022,.021]]],axis=0);vals=[]
for x,y,t,s,q in old_tracks():
 if not (-19.7<x<27.7 and -2.7<y<8.7):continue
 r=np.array([[np.cos(t),np.sin(t)],[-s*np.sin(t),s*np.cos(t)]])
 points=anchors@r+[x+20.,y+3.];uv=(points*2048./12.-.5).astype('f')
 a=cv2.remap(img,uv[:,None,:],None,cv2.INTER_LINEAR)[:,0,0].astype('f')/255.
 vals.append([np.mean(a[:5])-np.mean(a[5:9]),np.mean(a[:5]),np.mean(a[9:11]),a[-1]-a[-2]])
arr=np.array(vals);med=np.median(arr,axis=0);print('Visible steps:',len(arr),'toe separation, pad compression, main contact and rise into arch',np.round(med,4));print('Pad contrast upper decile',round(np.percentile(arr[:,0],90),4))
assert len(arr)>=48 and med[0]>.072 and np.percentile(arr[:,0],90)>.10,'connected, unarticulated toe ridge'
assert .128<med[1]<.41 and .31<med[2]<.67 and med[3]>.093,'lost old-step depth or arch'
