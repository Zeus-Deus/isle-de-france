"""The fall must lie on the real stone, wet it, thin out and come apart.

usage: check_run_water.py WATER_ART STONE_ART [PROJECT]
"""
from pathlib import Path
import sys,json,re
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
art,stone=map(Path,sys.argv[1:3]);root=Path(sys.argv[3]) if len(sys.argv)>3 else Path(__file__).resolve().parents[2]
book=json.loads((art/'manifest.json').read_text())
mats={m['name']:m for m in book['materials']}
assert 'M_RunWater' in mats,'the falling stream is still an opaque strip'
m=mats['M_RunWater'];look,throw=m['blocks']
assert m['kind']=='silver' and not m['mask'] and not m['double']
assert {'Transmit','Coverage','Alpha','Nrm','Rough','Spec','Parallax'}<=set(look['outputs']) and 'Glow' not in look['outputs']
assert throw['outputs']==['Bend'] and look['inputs']['Side']=='S:0' and look['inputs']['Clock']==throw['inputs']['Clock']=='Time'
code=look['code']
# Sample coordinates are (across, along). Require much finer detail across.
runs=[tuple(map(float,x)) for x in re.findall(r'across\*([\d.]+),along\*([\d.]+)\+Clock\*[\d.]+',code)]
assert len(runs)==2 and all(a>4.*b for a,b in runs),runs
pool=mats['M_MeterWater']['blocks'][0]['code']
assert 'froth' in pool and 'chop' in pool,'the stream lands without disturbing the pool'

rock,rt=load(stone/'SM_Headworks.bin');rock=rock[:,:3].astype(float)[rt]
def bed(x,y,below):
    """Highest masonry under each point, no higher than `below`."""
    out=np.full(len(x),-9.)
    near=rock[(rock[:,:,0].min(1)<106.02)&(rock[:,:,0].max(1)>105.55)&(rock[:,:,1].min(1)<y.max()+.01)&(rock[:,:,1].max(1)>y.min()-.01)]
    for a,b,c in near:
        u,w=b-a,c-a;d=u[0]*w[1]-u[1]*w[0]
        if abs(d)<1.e-12:continue
        s=((x-a[0])*w[1]-(y-a[1])*w[0])/d;q=((y-a[1])*u[0]-(x-a[0])*u[1])/d
        z=a[2]+s*u[2]+q*w[2];k=(s>=-1.e-9)&(q>=-1.e-9)&(s+q<=1+1.e-9)&(z<below)
        out[k]=np.maximum(out[k],z[k])
    return out

v,t=load(art/'SM_Chute.bin');p=v[:,:3].astype(float);film,edge=v[:,12],v[:,13]
beads=film>0
assert beads.sum()>200,'nothing leaves the landing'
sheet=~beads&(p[:,2]<1.432)&(p[:,0]>105.655)&(edge<.999)
assert sheet.sum()>800,'no sheet on the tray'
for mouth in (-6.197,-5.854,-5.511,-5.168):
    x,y,z=p[sheet].T
    on=z-bed(x,y+mouth,1.4125);flat=(x>105.832)|(x<105.788)
    # Pegs are allowed to stand out of it. The slab itself never is.
    low=z-np.where(x>105.832,1.412,1.362)
    assert low[flat].min()>-.0002 and low[flat].max()<.0095,('the water floats above the stone',mouth,low[flat].min(),low[flat].max())
    assert on[flat].max()<.0095,(mouth,on[flat].max())
rim=sheet&(abs(edge)<.02)
assert np.median(p[rim,2]-np.where(p[rim,0]>105.81,1.412,1.362))<.0015,'the sheet has a cut edge instead of a contact line'
assert (edge<-.5).sum()>150,'dry stone right up to the water'
column=~beads&(p[:,2]>1.45);r=np.linalg.norm(p[:,:2]-[105.936,0],axis=1)
# Across a level sheet the skin is smooth. Built-in ribs photograph as weave.
flat=sheet&(p[:,0]>105.70)&(p[:,0]<105.76)&(abs(edge)>.45)
for x in np.unique(p[flat,0].round(4))[::9]:
    k=flat&(abs(p[:,0]-x)<.0006)
    if k.sum()<9:continue
    o=np.argsort(p[k,1]);z=p[k,2][o];turns=(np.diff(np.sign(np.diff(z)))!=0).sum()
    assert turns<=2,('ribs across the sheet',x,turns)
assert 'mul(bent-axis,' in code,'refraction moves the stone even where the water is flat'
face=~beads&(p[:,0]>105.80)&(p[:,0]<105.822)&(p[:,2]<1.41)
assert v[face,14].min()>.99 and v[column,14].max()<.01,'the wet stone stops at the top of the step'
top=column&(p[:,2]>1.8);foot=column&(p[:,2]<1.5)
assert r[foot].max()<.8*r[top].max(),'a falling column speeds up and must narrow'
run,_=load(art/'SM_Runout.bin');q=run[:,:3].astype(float)
assert np.ptp(q[(q[:,2]>1.2)&(run[:,12]==0),1])>2.*np.ptp(q[(q[:,2]<.74)&(run[:,12]==0),1])
assert run[(run[:,12]==0)&(q[:,2]<.8),13].max()<.75,'the foot of the fall never tears'
cpp=(root/'Source/Morne/Intake.cpp').read_text()
assert 'M_RunWater' in cpp and 'TEXT("Side")' in cpp
print('Column, landing, sheet on all four beds, damp margin, brink and torn foot agree with the stone.')
