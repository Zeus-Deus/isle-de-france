"""Read both sheets and the fourth delivery from the public walk.

Use the terminal and tumbler geometry together, in their *installed* poses.
The counters aren't navigation blockers or ray trace collisions in Unreal.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

hall,roll=map(Path,sys.argv[1:3])
parts={}

def add(tag,folder,where=0.,pitch=0.,index=''):
    v,t=load(folder/('SM_'+tag+'.bin'));p=v[:,:3].astype(float)
    a=np.deg2rad(pitch);c,s=np.cos(a),np.sin(a)
    p=p@np.array([[c,0,s],[0,1,0],[-s,0,c]])+where
    f=p[t];parts[tag+index]=f[(f.max(1)>[103.69,-6.34,.66]).all(1)&(f.min(1)<[106.74,-.70,2.1]).all(1)]

for tag in ('MeasureStreet','Headworks','Clockwork','Reed','Charge'):add(tag,hall)
add('Flap',hall,[105.536,-5.168,1.176])
for j,y in enumerate((-4.,-1.43)):
    for tag in ('Carbon','CarbonStand'):add(tag,roll,[105.64,y,1.485],-22. if tag=='Carbon' else 0.,str(j))

faces=np.vstack(list(parts.values()))
ids=np.repeat(list(parts),[len(a)for a in parts.values()]);lo,hi=faces.min(1),faces.max(1)

def ray(eye,point,skip=None):
    eye=np.array(eye);q=np.array(point);forward=q-eye
    keep=(lo<np.maximum(eye,q)+1.e-6).all(1)&(hi>np.minimum(eye,q)-1.e-6).all(1)
    if skip is not None:keep&=ids!=skip
    f=faces[keep];a,b,c=f.transpose(1,0,2);u,v=b-a,c-a;h=np.cross(forward,v);s=eye-a;w=np.cross(s,u)
    dot=lambda x,y:(x*y).sum(-1)
    det=dot(h,u)
    with np.errstate(divide='ignore',invalid='ignore'):
        i=dot(h,s)/det;j=dot(forward,w)/det;d=dot(w,v)/det
        hit=(abs(det)>1.e-10)&(i>=0)&(j>=0)&(i+j<=1.)&(d>1.e-6)&(d<.99999)
    return sorted(set(ids[keep][hit].tolist()))

n=0;blocked=[]
for j,y in enumerate((-4.,-1.43)):
    for x in (104.14,104.67,105.30):
        for off in (-.55,0.,.55):
            for u in (.06,.26,.74,.939):
                for v in (.11,.61,.848,.949):
                    a=np.deg2rad(22.);c,s=np.cos(a),np.sin(a);z=.163-.326*v
                    face=(105.64-.016*c+s*z,y+.502*(u-.5),1.485+.016*s+c*z)
                    hit=ray([x,y+off,1.94],face,'Carbon'+str(j));n+=1
                    if hit:blocked.append((x,off,u,v,hit))
print('paper rays',n,len(blocked),blocked[:2]);assert not blocked
k=0
for x in (103.88,104.10,104.52,104.75,104.95):
    for y in (-5.99,-5.75,-5.60,-5.46,-5.31):
        for z in (1.83,1.94,2.03):
            for target in ((105.601,-5.168,1.37),(105.501,-5.52,1.161),(105.592,-5.86,.947)):
                hit=ray([x,y,z],target);k+=1
                if hit:blocked.append((x,y,z,target,hit))
print('witness rays',k,len(blocked),blocked[:4]);assert not blocked
assert ray((106.715,-4.72,.86),(105.19,-4.80,.81))
print('Both knocks, both endorsements, falling water, bypass and heel read; opaque negative control.')
