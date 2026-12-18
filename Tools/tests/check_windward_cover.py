"""The slope below B, from real survey bedding, not the walk's perimeter.
Gully stone and dwarfed crowns must break up the bare ridge without closing
any pitch or the takeoff apron. Upper sky, air lanes and shoreline stay clear.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from traverse import Thread
from assets import load
p,bed,rocks,cover=map(Path,sys.argv[1:]);sets=json.loads((p/'placement.json').read_text())['stands'];t=Thread()
bytype=lambda word:[g for g in sets if g['mesh'].startswith(word) and g['folder']=='Ravine']
stone=bytype('SM_Skarn');grove=bytype('SM_Islet');assert len(stone)>=5 and len(grove)>=5,'bare brown slope'
contour=Field(bed);collection=[]
for which,stems,lib in [('stone',stone,rocks),('crown',grove,cover)]:
 data=[]
 for g in stems:
    assert not g['collision'] and not g['trace'] and g['shadow'] and g['cull']>=62000
    a=np.array(g['poses']);p0=a[:,:3]*.01;u,k=t.kd.query(p0[:,:2]);v,_=load(lib/(g['mesh']+'.bin'))
    rad=np.linalg.norm(v[:,:3],axis=1).max()*a[:,6:9].max(1);height,normal=contour.surface(p0[:,:2]);buried=height-p0[:,2]
    assert np.isfinite(height).all() and buried.min()>.025 and buried.max()<2.65 and (u-rad).min()>1.4
    delta=p0-[-154.54,796.41,247.71];along=delta@np.array([-.1834,-.983,0.]);side=delta@np.array([.983,-.1834,0.])
    assert not np.any((along>0)&(abs(side)<rad+4.)&(p0[:,2]+rad>247.6-.177*along)),'blocked sight line'
    data.append(np.c_[p0,rad,u,a[:,6:9]])
 q=np.vstack(data);near=q[(q[:,1]>600)&(q[:,1]<783)&(abs(q[:,0]+154.54)<99.)]
 print(which,'count, below camera, median relief, nearest route m',len(q),len(near),round(np.median(q[:,3]),2),round(q[:,4].min(),2))
 assert (len(near)>294 and np.ptp(q[:,6])>1.3 and np.median(q[:,3])>1.22)if which=='stone'else(len(near)>119 and np.ptp(q[:,7]/q[:,5])>.46)
 collection.append(len(q))
assert sum(collection)<6500
