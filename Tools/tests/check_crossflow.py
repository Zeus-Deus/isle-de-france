"""Matched in-engine coverage of the ledges and backwash. Use a resolved
rectangle of stony wash and a distant background patch in a separate line view;
this is evidence of a local motion response, not a velocity measurement.
"""
import sys,json,csv,cv2
from pathlib import Path
import numpy as np

def pair(p,q,route):
    p,q=Path(p),Path(q)
    m,n=[json.loads((d/'take.json').read_text()) for d in (p,q)]
    assert m['route']==n['route']==route
    for k in ('w','h','frames','rate','wet_memory','beach_foam','bore','wash_rocks','spectral','screen','refract'):
        assert m[k]==n[k],k
    assert m.get('crossflow')==1 and n.get('crossflow')==0,'no channel-isolation control'
    assert m['bore'] and m['wash_rocks']
    rows=[list(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
    assert len(rows[0])==len(rows[1])==m['frames']
    for a,b in zip(*rows):
        for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert a[k]==b[k],k
    return p,q,m

p,q,m=pair(*sys.argv[1:3],'basalt');a,b,n=pair(*sys.argv[3:],'line')
assert m['frames']>=4*m['rate'] and n['working_hdr']
frames=[]
for j in range(0,m['frames'],2):
    A,B=[cv2.imread(str(path/f'view_{j:05d}.png')) for path in (p,q)]
    assert A.shape==B.shape==(m['h'],m['w'],3)
    h,w=A.shape[:2];delta=cv2.absdiff(A,B).mean(2);r=delta[int(h*.125):int(h*.406),int(w*.146):int(w*.412)]
    far=delta[int(h*.84):int(h*.99),int(w*.36):int(w*.78)]
    patches=np.array([np.mean(y>24.) for y in np.array_split(r,7,axis=1)])
    frames.append([np.mean(r>14.),np.mean(far>15.),np.std(patches),np.percentile(r,95)])
f=np.array(frames);x,y=[cv2.imread(str(d/'view_00000.png')) for d in (a,b)]
control=np.mean(cv2.absdiff(x[:360],y[:360]).mean(2)>11.)
print('p5/50/95 changed near ledge, dry sand, spread across sectors and p95 of difference',np.round(np.percentile(f,[5,50,95],axis=0),4),'sky',round(control,5))
assert np.median(f[:,0])>.035 and np.std(f[:,0])>.009 and np.median(f[:,2])>.015 and np.max(f[:,3])>30,'no differentiated response by the ledges'
assert np.median(f[:,1])<.025 and control<.005,'non-local change'
