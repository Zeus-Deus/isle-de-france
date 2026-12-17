"""Check sand/coral-bottom variation following measured water-relative depth.
Keep the dry dune and pale sand lanes free of a dyed blanket of dark green.
"""
from pathlib import Path
import sys,cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
p=Path(sys.argv[1]);bank=cv2.imread(str(p/'T_Drift.png'),-1)[:,:,0].astype('f')/255.
x=(np.arange(4096)+.5)/32.-64.;d=coast(x)[None,:]-((np.arange(2048)+.5)/32.-36.)[:,None];x=x[None,:]
patches=[]
for left,right in ((-16,-4),(-4,5),(5,13),(13,28)):
    q=bank[(x>left)&(x<right)&(d>2.66)&(d<6.05)]
    row=[np.mean(q),np.std(q),np.mean(q>.235),np.mean(q<.09)]
    print('Upper bed x:',left,right,'B mean, sigma, broken mats, clear lanes',np.round(row,4));patches.append(row)
a=np.array(patches)
assert np.all((a[:,1]>.079)&(a[:,2]>.033)&(a[:,3]>.24)) and a[:,0].max()<.34,'featureless lagoon or blanket growth'
close=bank[(abs(x)<6)&(d>.05)&(d<1.6)]
assert close.mean()<.10,'growth on exposed sand'
