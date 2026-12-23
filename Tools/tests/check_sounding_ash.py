"""Read the actual surface packing, not the colours in the recipe.

The cord has to stand out beside a polished spot on a much duller rail.
Usage: check_sounding_ash.py LIBRARY
"""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def inspect(folder):
    v,_ = load(folder/'SM_FreightPost.bin')
    x,y,z = ((v[:,:3]-[106.69,2.36,-3.52150])*[-1,-1,1]).T
    edge = (abs(x-.615)<.0002)&(abs(y)<.27)&(z>.983)&(z<1.064)
    wear = (abs(x-.57)<.024)&(abs(y-.15)<.097)&(z>1.0744)
    cord = (abs(np.hypot(x-.227,z-1.024585618)-.0098)<.00006)&(y>-.32)&(y<-.12)
    assert edge.sum()>500 and wear.sum()>100 and cord.sum()>1500
    l = v[:,14:17] @ [.213,.715,.072]
    grain = l[edge].std()/l[edge].mean()
    ash,rub,fibre = (np.median(l[t]) for t in (edge,wear,cord))
    print('Edge variation and median albedo: ash, touch, line',grain,ash,rub,fibre,flush=True)
    assert .07<grain<.19, 'striping across the entire front draws the eye away from the contact'
    assert ash*1.35<rub<fibre*.84, 'the polished spot reads brighter than the witness cord'
    assert .43<np.median(v[wear,17])<np.median(v[edge,17])-.05
    assert np.median(v[cord,17])>.63 and np.max(v[cord,12])==0.


if __name__=='__main__':
    inspect(Path(sys.argv[1]))
