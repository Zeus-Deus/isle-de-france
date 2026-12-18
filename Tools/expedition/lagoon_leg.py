"""Short lower unit for the lagoon launch. Steering pivots are unchanged."""
from pathlib import Path
import sys
import numpy as np
from assets import Assets
from launch import Yard,engine,tarnish,KINGPIN


def build(lib):
    unit=Yard();engine(unit);tarnish(unit)
    for points,*_ in unit.parts:
        # Shorten just the cast housing between the yoke and anti-spray
        # plate. Gearbox, vents, shaft, inlet and skeg move together.
        points[:,2]+=.127*np.clip((.23-points[:,2])/.33,0.,1.)
        points-=KINGPIN
    unit.write(lib,'SM_LaunchLagoonGear')


if __name__=='__main__':
    place=Path(sys.argv[1]);assert not place.exists()
    lib=Assets(place);build(lib);lib.commit()
