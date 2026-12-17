"""Image evidence for the dark blue water behind a narrow, discontinuous surf line.
No color HUD, horizon overlay or forced white seam is acceptable."""
from pathlib import Path
import sys,cv2,numpy as np

def probe(k):
    rgb=cv2.imread(str(Path(k)/'view_00000.png'),cv2.IMREAD_COLOR)[:,:,::-1].astype('f'); h,w=rgb.shape[:2];assert (h,w)==(1080,1920)
    center=rgb[530:562,235:1156]; y=center@np.array([.213,.715,.072],dtype='f'); horizon=np.argmin(np.diff(y.mean(1)))+1
    assert 5<=horizon<=14; sea=y[horizon:horizon+5];line=y[horizon+4:horizon+13];navy=center[horizon:horizon+5,:,2]-center[horizon:horizon+5,:,0];
    return np.array([np.mean(sea),np.mean(navy),np.percentile(line,96)-np.median(sea),np.mean(np.max(line,axis=0)>184.),np.mean(np.ptp(line,axis=0))])
a,b=map(probe,sys.argv[1:]);print('dark sea Y, blue-red, foam delta, whitecap fraction, avg breaker amplitude',np.round(a,3),'to',np.round(b,3))
assert b[1]>a[1]+6 and b[0]<a[0]*1.04,'sea edge remains pale'
assert b[2]>a[2]+9 and b[4]>a[4]+6,'breaking line insufficiently distinct'
assert .015<b[3]<.89,'crest appears as a continuous line or missing'
