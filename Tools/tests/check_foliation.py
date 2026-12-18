"""The boot and hand line must be eroded into a continuous shoulder, not a ladder.
Reject strong almost-periodic cup silhouettes or a flat bare slab behind them."""
from pathlib import Path
import sys,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1])
for i in range(3):
    v,f=load(p/f'SM_Pitch{i}.bin');b=np.loadtxt(p/f'pitch{i}.csv',delimiter=',',skiprows=1)
    x,y,z=v[:,:3].T;d=x-.296*z
    # The darkest region of the seam behind the grips should have genuine
    # broken depth, not a centimetre of noise on a single ruled curtain.
    between=(abs(y)<.119)&(z>.01)&(z<b[-1,2]-.5)&(d>.012)&(d<.38)
    sample=d[between];print('pitch',i,'fissure extent cm',np.round(np.percentile(sample,[4,25,50,75,96])*100,1))
    assert np.percentile(sample,96)-np.percentile(sample,4)>.117
    # Probe the width of the leading edge for each step, excluding the mantel.
    width=[];grade=[]
    for X,Y,Z in b[2:-3,:3]:
        pick=(abs(z-Z)<.054)&(abs(y-Y)<.58)&(x<X+.167)&(x>X-.06)
        yy=y[pick];width.append(np.ptp(yy));grade.append(np.sum(x[pick]<X+.083))
    print('Width variation m',np.std(width),'median near lip count',np.median(grade))
    assert np.std(width)>.096 and np.percentile(width,80)>.436
    # Nearby *separate* boulders can give the same width samples as a long
    # seam. Follow only the connected stone actually carrying the fingers.
    groups,ids=connected_components(coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,1).ravel())),shape=(len(v),len(v))),directed=False)
    breadth=[]
    for X,Y,Z in b[2:-3,:3]:
        point=np.array([X+.08,Y,Z]);p0=np.argmin(np.sum((v[:,:3]-point)**2,axis=1));same=ids==ids[p0]
        breadth.append(np.ptp(y[same]))
    print('Attached shelf p10/50/90 m',np.round(np.percentile(breadth,[10,50,90]),2))
    assert np.median(breadth)>.62 and max(breadth)>1.1,'separate shoe-sized cups'
