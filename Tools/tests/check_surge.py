"""Do not ship a swimming or camera-following water sheet. Verify the swash lip
sweeps more than a foot and that a reflective wet strip survives its retreat."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text()); assert m['route']=='wash' and m['frames']>=4*m['rate'],'no full wash cycle'
width=m['w'];height=m['h']; strips=[]
for i in range(m['frames']):
    rgb=cv2.imread(str(p/f'view_{i:05d}.png'))[:,:,::-1].astype('f')
    sel=rgb[int(.095*height):int(.92*height),int(.485*width):int(.52*width),:];strips.append(sel.mean(axis=1))
a=np.array(strips);y=a@np.array([.213,.715,.072],dtype='f');d=a[:,:,1]-a[:,:,0]; cursors=[]
for r in d:
    # Foam is neutral under the specular streak. Compare with the warm dry
    # reference at the foot of the same column, not turquoise water alone.
    ids=np.flatnonzero(r>np.mean(r[-40:])+10.);
    if ids.size:cursors.append(int(ids[-1]))
print('Number of frames, edge movement in pixels P5/50/95, highlight fraction',len(cursors),np.percentile(cursors,[5,50,95]) if cursors else [],(y>189).mean())
assert len(cursors)>.75*len(a)
assert np.ptp(np.percentile(cursors,[5,95]))>height*.093 and np.median(np.std(y,axis=0))>3,'immobile lip'
assert np.mean(y>189)>.005,'no exposed specular/foam highlights'
