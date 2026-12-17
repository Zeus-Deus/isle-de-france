"""Check every large near root in the live population, not just the first tree.
The smaller secondary axes must roll fully into a slope; an arbitrary truncation at
zero elevation leaves open tubes on downhill instances. Include main flares as well.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial.transform import Rotation
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k)for k in ('coast','filao')]
from wood import Tree,A,B,C,D
from tideline import Ground
p=Path(sys.argv[1]);g=Ground(p);sites=json.loads((p/'placement.json').read_text())['stands'];sites=[a for a in sites if a['mesh'].endswith('Bark')and a['collision']]
h=[];total=0;worst={}
for tag,seed,design in zip('ABCD',[2937,5471,4809,8915],[A,B,C,D]):
    tree=Tree(seed);tree.native=True;tree.scaffold(design);carrier=[]
    for start,line,sides,kind in tree.strokes:
        if kind!='root':continue
        carrier.append([*line[-1,:3],line[-1,3],sides]);total+=1
    root=np.array(carrier)
    for m in sites:
        if m['mesh']!='SM_Filao'+tag+'Bark': continue
        for x,y,z,yaw,pitch,roll,sx,sy,sz in m['poses']:
            r=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True)
            pos=r.apply(root[:,:3]*np.array([sx,sy,sz]))+np.array([x,y,z])*.01
            reach=pos[:,2]+1.37*root[:,3]*max(sx,sy,sz)-g.height(*pos[:,:2].T)
            worst[tag]=max(worst.get(tag,-100.),max(reach));h.extend(reach)
h=np.asarray(h);print('Visible root cut risk / total, worst per species in m',int(np.sum(h>-.005)),len(h),{k:round(float(v),3) for k,v in worst.items()})
assert total>130 and len(h)>600
assert h.max()<-.005,'an open tip can rise above ground on the slope'
