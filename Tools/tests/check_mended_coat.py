"""Check that the small repair under Oren's jaw reads as cloth, not exposed skin.
Usage: check_mended_coat.py FITTED
"""
from pathlib import Path
import sys
import numpy as np


def inspect(folder):
    with np.load(folder/'Oren.npz', allow_pickle=False) as d:
        x,y,z = d['p'].T
        # Look at the actual dyed outer collar on the working side. A thread
        # may be pale; the broad cloth beneath it must remain distinct.
        region = (d['surface']==2) & (x>.021) & (y>.006) & (y<.079) & (z>1.417) & (z<1.53)
        colour = d['albedo']
        faces = d['tri'][region[d['tri']].all(1)]
        pts = d['p'][faces]
        area = np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)*.5
        cloth = colour[faces].mean(1)
        light = cloth @ [.213,.715,.072]
        red,green,blue = cloth.T
        warm = (red>1.65*green) & (blue>.64*green)
        assert area.sum()>.004 and area[warm].sum()>.0004, 'lost the old red repair'
        high = area[(light>.20) & warm].sum()/area.sum()
        print('Collar cm2, repaired cm2, bright red area fraction:',
              area.sum()*1.e4, area[warm].sum()*1.e4, high, flush=True)
        assert high<.05, 'the washed patch competes with the jaw in the bowed pose'
        assert np.ptp(light[warm])>.07, 'no contrast between the old and new yarn'


if __name__=='__main__':
    inspect(Path(sys.argv[1]))
