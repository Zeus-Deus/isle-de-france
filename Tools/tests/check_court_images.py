"""Test the story sight lines in 24 fps player masters. Not a substitute for review."""
from pathlib import Path
import sys,csv,json,cv2,numpy as np
cv2.setNumThreads(1)
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());h,w=m['h'],m['w']
assert m['route']=='tideline' and m['rate']==24 and w>=960 and not m['pending']
gate=list(csv.DictReader((p/'gate.csv').open()));assert len(gate)==m['frames']
f=lambda k:np.array([float(i[k])for i in gate]);stage=f('stage');x=f('x');inside=f('inside')==1

def sample(label,mask):
    use=np.flatnonzero(mask);assert len(use)>12,label
    rows=[]
    for i in use[::max(1,len(use)//32)]:
        data=np.memmap(p/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))[:,:,:3]
        v=cv2.cvtColor(data,cv2.COLOR_BGR2GRAY).astype('f')
        # The emitter and right hand are below the receiver. Keep them out of contrast estimates.
        region=v[int(.12*h):int(.66*h),int(.055*w):int(.94*w)]
        side=np.hstack([region[:,:w//4],region[:,-w//4:]])
        hi=np.abs(side-cv2.GaussianBlur(side,(15,15),2.65))
        lake=data[int(.68*h):int(.96*h),int(.09*w):int(.51*w)]
        rows.append([np.percentile(region,93)-np.percentile(region,7),np.mean(region>242),np.mean(np.minimum(hi,9.)),np.median(side),np.median(lake[:,:,0].astype('f')-lake[:,:,2].astype('f')),np.median(lake[:,:,1])])
    result=np.median(rows,axis=0);result[1]=max(r[1]for r in rows)
    print(label,'frames',int(use[0]),int(use[-1]),'contrast, max white frac, detail, luma, B-R, green',np.round(result,5));return result
problems=[]
def check(ok,why):
    if not ok:problems.append(why)
shelf=sample('at the lip',(x< -15.85)&(x> -16.7)&(stage==0))
port=sample('over the sill',(x> -8.7)&(x<1.6)&(stage==1))
lock=sample('two pulls',f('handle')>=0.)
passage=sample('deep flume',(stage==5)&(x>24)&(x<35.5))
check(shelf[0]>37.,'fall blends into path')
check(port[0]>26. and port[2]>.69,'no relief at the sill')
check(lock[1]<.004,'toggle highlight erases the grip')
check(passage[1]<.004 and passage[2]>.75 and 21.<passage[3]<92.,'luminous or blank street')
if stage.max()>=8:
    pool=sample('first air',(stage==6)&(x>75.78)&(f('mask')>.985)&(f('back')==0))
    room=sample('dais',(x>90.)&(stage==8)&(f('back')==0))
    check(pool[4]<86. and 15.<pool[5]<157.,'the roofed pool glows like open sky')
    check(room[1]<.004 and room[2]>.75 and room[0]>54.,'unreadable stop or overexposed hand-light')
assert not problems,problems
print('Check moving highlights, shadows, gestures and surfaces by eye.')
