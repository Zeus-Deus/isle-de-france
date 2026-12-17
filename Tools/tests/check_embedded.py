"""Pivot height is not root contact. Test the lowest mesh vertices after placement
and rotation on the sampled beach, not the position of the actor origin."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());g=Ground(p)
d=[];label=[]
for s in plan['stands']:
    if not s['mesh'].startswith(('SM_Fern','SM_Pervenche','SM_Bush','SM_Scrub')): continue
    file=p/(s['mesh']+'.bin');_,n,_,_=np.fromfile(file,'<u4',4)
    q=np.memmap(file,'<f4',mode='r',offset=16,shape=(n,18))[:,:3]
    roots=q[q[:,2]<q[:,2].min()+.023]
    for i,pose in enumerate(s['poses']):
        x,y,z,yaw,pitch,roll,sx,sy,sz=pose
        if abs(x)>5500 or y>2400:continue
        pts=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(roots*[sx,sy,sz])+np.array([x,y,z])*.01
        a=pts[:,2]-g.height(pts[:,0],pts[:,1]);d.append([a.min(),np.percentile(a,35)])
        label.append((s['mesh'],i))
d=np.array(d);print(len(d),'plants; root clearance (mm) min/50/95/max:',np.round(1000*np.percentile(d,[0,50,95,100],axis=0),2),'highest',label[d[:,0].argmax()]);assert len(d)>200
assert d[:,0].max()<-.008,'one or more rooted plants lack a buried base'
assert np.mean(d[:,1]>.005)<.025,'fine-stem clumps above ground'
