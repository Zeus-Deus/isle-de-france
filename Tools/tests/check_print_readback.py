"""Both eyes see the same lagoon. The photographic negative alone lacks the
rubber eye cup and alignment wires. The real lens must retain them, and
the book shown in the same take must contain the newly printed photograph.
"""
from pathlib import Path
from PIL import Image
import sys,numpy as np,csv,json,hashlib
from scipy.ndimage import gaussian_filter
live,negative,paper=map(Path,sys.argv[1:]);m=json.loads((live/'take.json').read_text());n=json.loads((negative/'take.json').read_text())
assert m['film_gate']==0 and n['film_gate']==1 and m['w']==n['w']==1600 and m['h']==n['h']==900
rows=lambda p,key:list(csv.DictReader((p/(key+'.csv')).open()))
for which in ('sighting','route'):
 a,b=rows(live,which),rows(negative,which);assert len(a)==len(b)==394
 for regular,clean in zip(a,b):
    for key in ('frame','opening','count','aligned','lens','spread') if which=='sighting' else ('frame','driver','pending','key','sun','x','y','z','yaw','pitch'):
        assert regular[key]==clean[key],(regular['frame'],which,key,regular[key],clean[key])
def frame(p,i):return np.array(Image.open(p/('view_%05d.png'%i)).convert('RGB')).astype('f')
for j in (92,142,255,282):
 x,y=[frame(p,j) for p in (live,negative)];dark=x.mean(-1)<68;light=y.mean(-1)>90;overlap=dark&light
 window=overlap[283:647,527:1073];visible=~dark[403:497,661:939]
 delta=np.abs(x-y)[403:497,661:939][visible].mean(1)
 print(j,'wire/rubber count',window.sum(),overlap.sum(),'centred median and p80 residual',np.percentile(delta,[50,80]))
 assert overlap.sum()>80000 and window.sum()>145 and visible.mean()>.87 and np.median(delta)<5
# Fit calibrated once on the pre-change fixed pose, then verify both atlas and
# normal late view. A correct count or a sealed source texture is not enough.
sheet=Image.open(paper/'T_FieldLetters.png').crop((2048,2048,4096,4096)).resize((2048,1280)).convert('L')
view=Image.fromarray(np.uint8(frame(live,382))).convert('L')
import cv2
cv2.setNumThreads(1);det=cv2.SIFT_create(nfeatures=3800,contrastThreshold=.018)
x,y=det.detectAndCompute(np.asarray(sheet),None);u,v=det.detectAndCompute(np.asarray(view),None)
a=[j for j,k in cv2.BFMatcher().knnMatch(y,v,k=2)if j.distance<.79*k.distance]
pts=np.float32([x[i.queryIdx].pt for i in a]);image=np.float32([u[i.trainIdx].pt for i in a]);H,ok=cv2.findHomography(pts,image,cv2.RANSAC,4.);print('Real page inliers',ok.sum(),'of',len(ok));assert ok.sum()>26
rect=cv2.warpPerspective(np.asarray(view),H,(2048,1280),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR)
for name,sel in [('negative',np.s_[249:745,132:840]),('letter',np.s_[184:1070,1100:1790])]:
 ref=gaussian_filter(np.asarray(sheet,dtype='f')[sel],3.).ravel();captured=gaussian_filter(rect[sel].astype('f'),3.).ravel();corr=np.corrcoef(ref,captured)[0,1];print(name,round(corr,4));assert corr>.64
