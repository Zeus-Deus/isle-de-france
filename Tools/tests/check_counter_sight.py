"""Can an arriving walker see a working side through the actual masonry?
Use the fixed entrances, not an unobstructed view from inside the race.
All coordinates are metres in the local tide court frame.
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load

folder=Path(sys.argv[1])


def shell():
    walls=[]
    for tag in ('DryGardenBody','DryGardenTools','MeasureStreet','Headworks','Charge','SideDraw','Clockwork','Reed'):
        v,t=load(folder/('SM_'+tag+'.bin'));f=v[t,:3].astype(float)
        if tag=='SideDraw':f[:,:,1]+=1.66
        keep=(f.max(1)>[101.,-7.7,.50]).all(1)&(f.min(1)<[107.8,-1.,2.74]).all(1)
        walls.append(f[keep])
    return np.concatenate(walls)


def blocked(f,eye,target):
    # Finite open segment, both windings. The workers' tools are not
    # physics bodies and cannot be tested with a navigation sweep.
    a,b,c=f.transpose(1,0,2);u,v=b-a,c-a;direction=target-eye
    h=np.cross(direction,v);s=eye-a;q=np.cross(s,u)
    dot=lambda x,y:np.sum(x*y,axis=-1)
    det=dot(h,u)
    with np.errstate(divide='ignore',invalid='ignore'):
        i=dot(h,s)/det;j=dot(direction,q)/det;d=dot(q,v)/det
        hit=(abs(det)>1.e-10)&(i>=0)&(j>=0)&(i+j<=1)&(d>1.e-5)&(d<.99999)
    return int(hit.sum())


walls=shell()

def check(eye,target,size):
    eye=np.array(eye);target=np.array(target)
    lo=np.minimum(eye,target)-size;hi=np.maximum(eye,target)+size
    band=walls[(walls.max(1)>lo).all(1)&(walls.min(1)<hi).all(1)]
    return sum(not blocked(band,eye,target+[0.,y,z]) for y in np.linspace(-size,size,5) for z in np.linspace(-size,size,5))


high=(101.38,-6.32,1.94);low=(101.39,-2.,1.94)
face=check(high,(106.61,-5.052,1.845),.070)
hand=check(high,(106.257,-4.793,1.568),.042)
reverse=check(low,(106.74,-3.252,1.997),.069)
link=check(low,(105.907,-3.521,1.51),.039)
# Before approaching the desk the channel is in silhouette and the two
# disturbed water surfaces can be distinguished from the same footprint.
step=(104.1,-5.60,1.94)
rim=check(step,(105.602,-5.168,1.373),.012)
cut=check(step,(105.502,-5.52,1.162),.009)
ward=check(step,(105.641,-5.854,.904),.021)
print('Clear rays of 25: face, grip, filter lane, link, lip, spill, landing:',face,hand,reverse,link,rim,cut,ward)
assert min(face,hand,reverse,link)>=18,'the high or low door shows a wall instead of a working shift'
assert min(rim,cut,ward)>=20,'a solid hides the delivery from the towpath'
assert check(high,(106.7,-2.31,1.83),.06)==0,'ray control through the old wall'
