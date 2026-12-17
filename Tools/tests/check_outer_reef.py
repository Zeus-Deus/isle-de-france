"""Read unresolved reef energy as integrated columns at the standing eye.
Do not require foam to be white in every 1-2px silhouette, or count glints at right.
"""
from pathlib import Path
import sys,csv,cv2,json,numpy as np

def probe(p):
    m=json.loads((p/'take.json').read_text());assert m['route']=='line' and m['w']==1344 and m['h']==756 and m['frames']==96
    rows=list(csv.DictReader((p/'route.csv').open()))
    # Breathing moves the eye even with no step. Compare both complete
    # trajectories exactly so a different pitch or time cannot pass.
    fixed=('eyex','eyey','yaw','sun');assert len(rows)==96 and len(set(tuple(x[k] for k in fixed) for x in rows))==1
    path=[tuple(x[k] for k in (*fixed,'eyez','pitch','roll','world')) for x in rows]
    frames=[]
    for i in range(96):
        a=cv2.imread(str(p/f'view_{i:05d}.png'))
        frames.append(a[375:398,175:765,::-1])
    rgb=np.array(frames,dtype='f');y=rgb@np.array([.213,.715,.072],dtype='f')
    rgb0=rgb[:,4:6].mean(1);deep=rgb0[:,:,2]-rgb0[:,:,0];lagoon=rgb[:,14:22].mean(1)
    crest=y[:,6:14].max(1);height=(crest>184.).mean(1)
    return path,np.array([np.median(deep),np.median(lagoon[:,:,1]-lagoon[:,:,0]),np.median(height),np.std(height),np.median(crest.std(0)),np.percentile(y[:,4:9],95)])

(rx,x),(ry,y)=map(lambda k:probe(Path(k)),sys.argv[1:]);assert rx==ry
print('Navy B-R, lagoon G-R, white columns / sigma, moving edge sigma, luminous p95:',np.round([x,y],4))
assert y[0]>x[0]+3. and y[1]>14.,'deep sea has no distinct blue behind turquoise'
assert .055<y[2]<.76 and y[3]>.008 and y[4]>.77*x[4] and y[5]<241.,'steady white rail or no breakers'
