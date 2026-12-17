"""The edge of a coastal thicket is not a hedge. Measure footprint and
scale on instanced source geometry, and the irregularity of the leading edge.
Do not require the player's opening in the trees to close for coverage.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
p=Path(sys.argv[1]);g=Ground(p);data=[]
for st in json.loads((p/'placement.json').read_text())['stands']:
    if not st['mesh'].startswith(('SM_Bush','SM_Scrub')) or st['cull']!=15500:continue
    path=p/(st['mesh']+'.bin');_,n,_,_=np.fromfile(path,'<u4',4)
    v=np.memmap(path,dtype='<f4',mode='r',offset=16,shape=(n,18));dx,dy,dz=np.ptp(v[:,:3],axis=0)
    q=np.array(st['poses']);x,y,z=q[:,:3].T*.01
    data.extend(np.c_[x,y-coast(x),z-g.height(x,y),q[:,6],q[:,8],dx*q[:,6]*.67+dy*q[:,7]*.33,dz*q[:,8]])
x,b,z,sx,sz,w,h=np.asarray(data).T
assert len(x)>400 and np.min(b)>8.95 and not ((np.abs(x)<2.) & (b<15.) & (h>.46)).any()
front=(abs(x)<26)&(b<21);rear=(abs(x)<26)&(b>=21)
assert front.sum()>44 and rear.sum()>34
print('Foreshore/back: width median, height median, p90 height',np.round([[np.median(w[j]),np.median(h[j]),np.percentile(h[j],90)]for j in [front,rear]],3))
assert np.median(h[front])<.87 and np.median(w[front])<1.15 and np.percentile(h[front],90)<1.76,'giant scaled leaves on the walk'
assert 1.17<np.median(h[rear])<2.61 and np.percentile(h[rear],95)>2.35,'missing rear understory or one giant wall'
assert np.percentile(z[front],90)<.01
bands=np.arange(-25.,26.,.5);depth=[]
for a in bands:
    near=abs(a-x)<1.08+.39*w
    depth.append(np.min(b[near]-.34*w[near],initial=31.))
bank=np.percentile(depth,[5,50,95]);print('Front 5/50/95, gap variation',bank.round(2),np.round(np.std(depth),2))
assert bank[0]<12.7 and bank[2]-bank[0]>6.8 and np.std(depth)>2.25,'straight planted margin'
