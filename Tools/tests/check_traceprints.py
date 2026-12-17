"""A low-angle out-and-back must create a visible step behind the player. Compare
actual same-clock game rendering to an explicit no-impression negative control."""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route']=='trail','missing walk-and-turn trail capture'
assert m['prints']>=5 and n['prints']==0 and m['frames']==n['frames'] and m['frames']>=100
moves=[]
for i in [0,1,-1]:
    f=m['frames']-1 if i<0 else i
    rgb=[cv2.imread(str(x/f'view_{f:05d}.png')).astype('f') for x in (p,q)]
    y=np.max(abs(rgb[0]-rgb[1]),axis=2);h,w=y.shape;area=y[int(h*.16):int(h*.84),int(w*.22):int(w*.78)]
    jumps=np.mean(area>18);glow=np.mean(area>43);moves.append(jumps)
    print('frame',f,'thresholded light-difference area',round(jumps,5),round(glow,5))
assert moves[-1]>moves[0]+.0015 and moves[-1]>.0025,'sand must retain a visible tread after walking past it'
assert moves[-1]<.18,'difference not localised'
