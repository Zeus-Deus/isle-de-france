"""Read the physical inner dial in the actual player view, no marker on the glass."""
from pathlib import Path
import sys,csv,json,cv2,numpy as np
from scipy.spatial.transform import Rotation
cv2.setNumThreads(1);p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate'];h,w=m['h'],m['w']
assert m['route']=='tideline' and not m['pending']
def read(k):
    with (p/(k+'.csv')).open()as f:r=list(csv.DictReader(f))
    assert len(r)==m['frames'] and all(i==int(q['frame'])for i,q in enumerate(r));return r
route,gauge,gate,boat,dive=map(read,['route','gauge','gate','launch','dive'])
def cols(q,n):return np.array([float(i[n]) for i in q])
def vec(q,k):return np.stack([cols(q,k+i)for i in 'xyz'],1)
view=Rotation.from_euler('ZYX',np.stack([cols(route,'yaw'),-cols(route,'pitch'),-cols(route,'roll')],1),degrees=True)
dial=view.inv().apply(vec(gauge,'dial')-vec(route,'eye'));size=.5*w/np.tan(np.deg2rad(cols(boat,'lens'))*.5)/np.maximum(.05,dial[:,0]);pixel=dial[:,1:]*np.stack([size,-size],axis=1)+[w*.5,h*.5]
reading=cols(gauge,'read')>.995;inside=cols(gate,'inside')>.5;wet=cols(dive,'wet')>.5;depth=cols(gate,'head')
for label,keep in [('shelf',~inside&wet),('bypass',inside&wet&(depth>.07)&(depth<.93)),('air',inside&~wet)]:
    idx=np.flatnonzero(reading&keep);assert len(idx)>fps*.75
    values=[]
    for i in idx:
        frame=np.memmap(p/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))
        x,y=np.rint(pixel[i]).astype(int);r=round(2.12*size[i]);assert r>=28
        v=cv2.cvtColor(frame[max(0,y-r):min(y+r+1,h),max(0,x-r):min(x+r+1,w),:3],cv2.COLOR_BGR2GRAY)
        yy,xx=np.mgrid[max(0,y-r):min(y+r+1,h),max(0,x-r):min(x+r+1,w)];q=v[(xx-x)**2+(yy-y)**2<r*r]
        lo,mid,hi,top=np.percentile(q,[10,50,96,99.5]);values.append([lo,mid,hi,top,hi-mid,float(np.mean(q>240))])
    a=np.asarray(values);print(label,len(idx),'samples from',idx[0],idx[-1],'[p10, p50, p96, p99.5, spread, white fraction] min / median / max',np.round(np.percentile(a,[0,50,100],axis=0),3),flush=True)
    assert np.max(a[:,5])<.006, (label, 'clipped dial')
    if label=='shelf':
        assert 55.<np.median(a[:,4])<126. and np.median(a[:,3])<213., 'shelf scale changed'
    else:
        assert np.median(a[:,4])>48. and np.min(a[:,4])>38., (label,'paint lost against the dial')
        assert np.max(a[:,3])<190. and np.median(a[:,1])<35., (label,'dial backlit like a screen')
print('The raised inner dial retains dark negative space and readable contrast. Check both needles in motion.')
