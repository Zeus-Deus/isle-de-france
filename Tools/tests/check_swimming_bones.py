"""Clearance on signed swimming transforms, including the actual palm mesh.

The controller's eye clearance alone says nothing about a shin, elbow, or the end of a blade.
Supply the take, shoe/skin directory, arm transfers, chart, rock insert and swim palms.
"""
from pathlib import Path
import sys,csv,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
sys.path.insert(0,str(Path(__file__).parent))
from assets import load
from check_dive_hands import grasp
p,coast,digits,chart=map(Path,sys.argv[1:5]);q=list(csv.DictReader((p/'dive.csv').open()))
assert q and 'lpalm_0' in q[0],'no native swimming bones'
active=np.array([i for i,row in enumerate(q) if int(row['swim'])==1]);assert len(active)>96
bed=np.memmap(chart,'<u2','r',offset=32,shape=(2913,2753))
rocks=np.memmap(sys.argv[5],'<i2','r',offset=32,shape=(1153,3585,2)) if len(sys.argv)>5 else None
opened='scull' in q[0]
mounted=loaded=np.zeros(len(q),dtype=bool)
if opened:
    assert rocks is not None and len(sys.argv)>6,'current swimming takes require rock and hand transfers'
    mounted,loaded=map(np.asarray,grasp(p,q))
    if loaded.any():
        assert len(sys.argv)>7,'supply the held torch hand transfer'
        grip=load(Path(sys.argv[7])/'SM_TorchHand.bin')[0][:,:3].astype(float)
def gap(xyz):
    x,y,z=xyz.T;u=(x+789.)/.375;v=(y+1044.)/.375
    i=u.astype(int);j=v.astype(int);s=u-i;t=v-j
    base=z-16.+.004*((bed[j,i]*(1-s)+bed[j,i+1]*s)*(1-t)+(bed[j+1,i]*(1-s)+bed[j+1,i+1]*s)*t)
    if rocks is None or x.max()<=-216. or x.min()>=232. or y.max()<=-128. or y.min()>=16.:return base
    u=np.clip((x+216.)*8.,0.,3583.999);v=np.clip((y+128.)*8.,0.,1151.999)
    i=u.astype(int);j=v.astype(int);s=u-i;t=v-j
    rock=z-.002*((rocks[j,i,0]*(1-s)+rocks[j,i+1,0]*s)*(1-t)+(rocks[j+1,i,0]*(1-s)+rocks[j+1,i+1,0]*s)*t)
    return np.minimum(base,rock)
labels=('palm','arm','sleeve','shoe','shin','thigh')
def series(k):return np.array([float(r[k])for r in q])
bad=[];flexes=[]
for j,k in enumerate(('l','r')):
    for tag in labels:
        mat=np.array([series(k+tag+'_'+str(d))for d in range(12)]).T.reshape(len(q),4,3)
        if tag=='palm':palm=mat
        if tag=='arm':forearm=mat
        # The clasp fits only the original positive forearm. The empty
        # left palm is still mirrored. Inspect the signed bases, not |det|.
        det=np.linalg.det(mat[active,1:]);expected=-1. if not j and tag in ('palm','arm','sleeve') else 1.
        if not j and tag=='arm':expected=np.where(mounted[active],1.,-1.)
        assert np.isfinite(mat).all() and np.max(np.abs(det-expected))<.0002,(k,tag,det.min(),det.max())
        if tag in ('palm','arm','sleeve'):
            name=digits/('SM_'+dict(palm='EdgeGrip',arm='LoadArm',sleeve='ReachSleeve')[tag]+'.bin')
            if tag=='palm' and opened:name=Path(sys.argv[6])/'SM_ScullHand.bin'
        else:name=coast/('SM_'+tag.title()+'Stride'+('Left' if not j else '')+'.bin')
        v,_=load(name);points=v[:,:3].astype(float);flex=v[:,13].astype(float)*1.18
        x,y,z=points.T;x=x-.01;z=z-.108
        clearance=[];lowest=[]
        for i in active:
            if tag=='shoe' and int(q[i].get('fins',0)):continue
            rot=mat[i,1:];off=mat[i,0]*.01
            model=points
            if j and tag=='palm' and loaded[i]:model=grip
            if tag=='palm' and not opened:
                theta=flex*float(q[i][k+'flex']);s=np.sin(theta);c=np.cos(theta)
                model=np.stack([x*c-z*s+.01,y,z*c+x*s+.108],1)
            # Skip detailed comparison only when the entire bounding sphere
            # is above mean sea or we are inspecting the distant seabed.
            if float(q[i]['clear'])>2.65:continue
            xyz=model@rot+off
            clearance.append(gap(xyz).min());lowest.append(i)
        if clearance:
            low=np.argmin(clearance);count=np.count_nonzero(np.array(clearance)<-.006)
            print(k+tag,'worst frame',lowest[low],'gap cm',np.round(np.array([min(clearance),np.median(clearance)])*100,2),'penetration frames',count)
            if min(clearance)<-.006:bad.append(k+tag)
    ratio=(palm[active,3]*forearm[active,3]).sum(1)
    bends=np.degrees(np.arccos(np.clip(ratio,-1,1)))
    print(k,'wrist bend median/max',np.percentile(bends,[50,100]).round(2),'frame',active[bends.argmax()])
    if np.max(bends)>65. or np.median(bends)>41.:bad.append(k+'wrist')
assert not bad,bad
print('Both hands, sleeves and legs measured against the installed sounding field.')
