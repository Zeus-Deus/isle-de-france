"""Check vine centrelines in *exported* geometry rather than a table of desired nodes.
Runners should nestle into sand, turn smoothly between leaves and vary their spacing.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]);g=Ground(p);samples=[];angles=[];spacing=[]
for m in json.loads((p/'placement.json').read_text())['stands']:
    if not m['mesh'].startswith('SM_Batatran'):continue
    f=p/(m['mesh']+'.bin');_,n,t,_=np.fromfile(f,'<u4',4)
    a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));v=a[:,:3].astype('f8')+np.array(m['poses'][0][:3])*.01
    pt=v[(a[:,12]==0)&(a[:,17]==0)].reshape(-1,6,3)[:,:5,:].mean(1)
    # One ring at the foot of a petiole is immobile too. Split out those
    # widely separated rings; only the real creeping stem has a continuous chain.
    for tube in np.split(pt,np.where(np.linalg.norm(np.diff(pt,axis=0),axis=1)>.067)[0]+1):
        if len(tube)<8:continue
        h=tube[:,2]-g.height(*tube[:,:2].T);samples.extend(h)
        di=np.diff(tube[:,:2],axis=0);spacing.extend(4.*np.linalg.norm(di,axis=1));di/=np.linalg.norm(di,axis=1)[:,None]
        angles.extend(np.rad2deg(np.arccos(np.clip((di[1:]*di[:-1]).sum(1),-1,1))))
h=np.asarray(samples);theta=np.asarray(angles);span=np.asarray(spacing)
print('p5/50/95 runner height mm / angle per subdivision / node interval m',np.round([np.percentile(k,[5,50,95])for k in (1000*h,theta,span)],3),'buried fraction',np.mean(h<0.))
assert .28<np.mean(h<0.)<.6 and -.002<np.median(h)<.0026 and np.percentile(h,96)<.0088,'taut runner above sand'
assert np.median(theta)>.44 and np.percentile(theta,98)<10.3 and .082<np.median(span)<.16 and np.std(span)>.018,'wire-like corners'
