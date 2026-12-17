"""Check weathered barefoot tracks in the fixed down-looking contact composition.
The protected shadow bins in these five windows come from the original contact survey.
Compression and a toe dimple must survive where a sharp trench used to be.
"""
from pathlib import Path
import sys,cv2,numpy as np
regions=[(846,624,1038,741),(1230,648,1438,792),(213,446,390,553),(531,453,701,557),(6,332,151,438)]
def inspect(target):
    p=Path(target); a=cv2.imread(str(p/'view_00000.png'),cv2.IMREAD_GRAYSCALE);assert a.shape==(1080,1920)
    deviations=(cv2.medianBlur(a,61).astype(float)-a);dist=[]
    for x,y,u,v in regions:
        local=deviations[y:v,x:u]
        dist.append([np.percentile(local,99),np.mean(local>47),np.std(local)])
    return np.array(dist)
a,b=map(inspect,sys.argv[1:]);print('dark-tail drop, steep coverage, local deviation:',np.round(a.mean(0),3),'->',np.round(b.mean(0),3))
assert b[:,1].mean()<a[:,1].mean()*.64,'print trench still too dark'
assert np.min(b[:,2])>6. and np.median(b[:,0])>16,'weathering removed whole trail'
assert np.ptp(b[:,0])>7,'tracks should weather unevenly'
