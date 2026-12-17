"""A silhouette-only torso, neck, head and swinging arms must complete the cast shadow."""
from pathlib import Path
import sys,numpy as np,json
p=Path(sys.argv[1]);q=json.loads((p/'manifest.json').read_text());m={i['name'] for i in q['meshes']}
for key in ('SM_Shirt','SM_ShadowBust','SM_ShadowArm'):
    assert key in m,key
    f=p/(key+'.bin');_,n,t,_=np.fromfile(f,'<u4',4);a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
    assert t>300 and np.isfinite(a).all() and (np.ptp(a[:,:3],axis=0)>.08).all()
    if key=='SM_ShadowBust':assert .79<a[:,2].max()<1.03 and a[:,2].min()<.15
    if key=='SM_ShadowArm':assert -.94<a[:,2].min()<-.58
print('Upper body shadow and waist geometry ready')
