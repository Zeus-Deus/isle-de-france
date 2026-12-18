"""Resolve shifting grain fronts in the near fan. A bright smooth curtain fails.
Use the fixed first pause, before raising the dial. No image regrading.
"""
from pathlib import Path
import sys,json,csv,numpy as np,cv2


def fan(folder,indices,w,h):
    cv2.setNumThreads(1)
    frames=[];texture=[];motion=[]
    for i in indices:
        raw=np.memmap(folder/('view_%05d.bgra'%i),'u1','r',shape=(h,w,4))
        part=raw[round(.132*h):round(.549*h),round(.639*w):round(.767*w),:3]
        # Compare 720p equivalents: the per-pixel threshold must not vary with resolution.
        y=cv2.resize(cv2.cvtColor(part,cv2.COLOR_BGR2GRAY),(164,300),interpolation=cv2.INTER_AREA)
        q=y.astype('f');fine=q-cv2.GaussianBlur(q,(0,0),1.25)
        body=cv2.GaussianBlur(q,(0,0),1.25)-cv2.GaussianBlur(q,(0,0),6.2)
        texture.append((fine.std(),body.std(),np.mean(abs(fine)>8.),np.mean(q>231.)))
        if frames:
            flow=cv2.calcOpticalFlowFarneback(frames[-1],y,None,.5,4,19,4,5,1.3,0)
            motion.append(np.median(flow[10:-10,10:-10].reshape(-1,2),axis=0))
        frames.append(y)
    fine,eddy,tips,white=np.median(texture,axis=0)
    u,v=np.median(motion,axis=0);fall=np.mean(np.asarray(motion)[:,1]>.6)
    print('Near carbonate fan',indices[0],indices[-1],'fine, moving clusters, tips and white',np.round([fine,eddy,tips,white],4),'flow x,y,down fraction',np.round([u,v,fall],3))
    assert 3.7<fine<13. and .04<tips<.37 and 4.<eddy<24.,'unresolved grain, silky streaks or excessive grit'
    assert white<.002 and .8<v<12. and v>abs(u) and fall>.68,'snow, flash or non-descending fan'


def verify(p):
    m=json.loads((p/'take.json').read_text());assert m['route']=='tideline' and m['rate']==24 and not m['pending']
    def read(name):
        with (p/(name+'.csv')).open()as f:rows=list(csv.DictReader(f))
        assert len(rows)==m['frames'] and all(i==int(q['frame'])for i,q in enumerate(rows));return rows
    ids=[]
    for i,(r,g,q)in enumerate(zip(read('route'),read('gate'),read('gauge'))):
        if g['stage']!='0' or abs(float(g['x'])+16.28)>.06 or abs(float(r['yaw'])+142.)>.12:continue
        if abs(float(r['pitch'])+33.8)<.45 and float(q['read'])<.02:ids.append(i)
    assert len(ids)>=24 and np.all(np.diff(ids[:24])==1),'missing stable view before consulting the gauge'
    fan(p,ids[:24],m['w'],m['h'])


if __name__=='__main__':verify(Path(sys.argv[1]))
