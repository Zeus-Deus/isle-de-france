"""An open rim on an exported below-pivot root may be above the *actual* sand.
Collapse UV/normal splits onto the exact position before counting boundary edges.
"""
import json,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]);g=Ground(p);worst=[]
for m in json.loads((p/'placement.json').read_text())['stands']:
    if not (m['mesh'].startswith('SM_Filao') and m['mesh'].endswith('Bark') and m['collision']): continue
    f=p/(m['mesh']+'.bin');_,n,t,_=map(int,np.fromfile(f,'<u4',4))
    xyz=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))[:,:3].astype('f8')
    index=np.memmap(f,'<u4',mode='r',offset=16+n*72,shape=(t,3))
    _,weld=np.unique(xyz.round(5),axis=0,return_inverse=True);weld=weld.ravel();face=weld[index]
    ribbon=np.column_stack((face.ravel(),np.roll(face,1,axis=1).ravel()))
    edges,count=np.unique(np.sort(ribbon,axis=1),axis=0,return_counts=True)
    boundary=np.unique(edges[count==1]);pts=xyz[np.isin(weld,boundary)&(xyz[:,2]<-.015)]
    assert np.count_nonzero(xyz[:,2]<-.095)>400, 'root skirt was discarded'
    h=[]
    for x,y,z,yaw,pitch,roll,sx,sy,sz in m['poses']:
        hit=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(pts*[sx,sy,sz])+np.array([x,y,z])*.01
        h.extend(hit[:,2]-g.height(*hit[:,:2].T))
    print(m['mesh'],len(m['poses']),'instances, exposed open points',np.sum(np.array(h)>0), 'maximum (m)',round(max(h,default=-1),3))
    worst.append(max(h,default=-1))
assert len(worst)==4 and max(worst)<-.005,'open edge intersects air beside a root'
