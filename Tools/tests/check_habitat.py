"""Independent footprint audit. A ride down the centre must not collide with cacti,
trees or boulders; litter belongs on soil, not a stereo billboard in the air.
"""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from traverse import Thread
from assets import load
p,bed,habitat,cliffs=map(Path,sys.argv[1:5]);q=json.loads((p/'placement.json').read_text());groups={}
for patch in q['stands']:
    groups.setdefault(patch['mesh'],[]).extend(patch['poses'])
assert all(key in groups for key in ('SM_Bell0','SM_Bell1','SM_Pad0','SM_Pad1','SM_Tussock0','SM_Tussock1')),'no understorey'
assert sum(len(rows)for name,rows in groups.items()if name.startswith('SM_Skarn'))>240,'no geology'
assert sum(len(rows)for name,rows in groups.items()if name.startswith(('SM_Curl','SM_Brush','SM_Pumice')))>1500,'no mulch'
t=Thread();g=Field(bed);rng=np.random.default_rng(4113);low=[];fallen=[];remaining=[];clear=2.
for name,items in groups.items():
    p0=np.array(items);xy=p0[:,:2]*.01;u,k=t.kd.query(xy)
    if name.startswith(('SM_Pad','SM_Tussock','SM_Bell')):
        v,_=load(habitat/(name+'.bin'));radius=np.linalg.norm(v[:,:2],axis=1).max();reach=p0[:,6]*radius
        if name.startswith('SM_Bell'):assert t.points[k,2].min()>120. and 1<=len(items)<=40
        if name.startswith('SM_Pad'):assert t.points[k,2].max()<51. and len(items)>=7
        margin=u-reach;clear=min(clear,min(margin));assert min(margin)>.38,(name,min(margin))
        low.extend(k)
    if name.startswith(('SM_Curl','SM_Pumice','SM_Brush')):
        h,n=g.surface(xy);delta=p0[:,2]*.01-h;assert np.max(delta)<.012 and np.min(delta)>-.047,(name,delta.min(),delta.max())
        fallen.extend(k)
    if name.startswith('SM_Skarn'):
        v,_=load(cliffs/(name+'.bin'));length=np.max(np.linalg.norm(v[:,:3],axis=1));margin=u-p0[:,6:9].max(1)*length
        assert np.min(margin)>.49,(name,margin.min());remaining.extend(k)
for arr in (low,fallen,remaining):
    counts=np.histogram(t.s[arr],bins=np.arange(0.,1321.,66.))[0]
    assert np.min(counts)>=2,counts
print('Tagging',len(low),'botanicals,',len(fallen),'mulch and',len(remaining),'outcrops; min botanical clearance m',round(clear,3))
