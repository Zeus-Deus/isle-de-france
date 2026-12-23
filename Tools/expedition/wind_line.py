"""The travelling sieve. Build the drying court and its suspended line.

X is the long direction. The rail is in hall metres. The shoes travel with
its two wheels on each side, above a fork that can reach under the cane.
Drive the pieces together from FWindRig; the reed sections only nest.
"""
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assets import Assets
from hardware import Kit
from hearth_stock import X, Y, Z, plank, turned, rod, stain
import wind_court
import east_throat


GREEN = ('41685c', .66, .32, .63)
WHITE = ('e0ca91', .49, .19, .29)
DARK = ('343026', .62, .41, .68)
COPPER = ('945237', .49, .63, .53)
BRASS = ('b77c40', .41, .68, .40)
POLISH = ('d1b078', .31, .75, .21)
LANE = -14.73


def way(k):
    # The hangers sit outboard of the grooves. Shorter ties at the two
    # ribs, long stubs bolted to the soffit in between. The end reaches
    # turn back on themselves to carry a pair of replaceable oak stops.
    stations = ((74.685, 3.288), (75.208, 3.145), (76.32, 3.289),
                (77.32, 3.288), (78.46, 3.291), (79.74, 3.290),
                (80.97, 3.289), (82.05, 3.147), (82.99, 3.289))
    for i, (x, roof) in enumerate(stations):
        plank(k, (x, LANE, 3.105), (.049, .647, .026), GREEN if i != 3 else COPPER)
        for s in (-1, 1):
            v = LANE+s*.28
            plank(k, (x, v, 3.041), (.051, .027, .142), GREEN, .003)
            # The yoke hangs from a sunk square nut, weathering below the joint.
            if roof > 3.2:
                rod(k, (x, v, 3.111), (x, v, roof-.012), .015, COPPER, 10)
                turned(k, (x, v, roof-.013), Z, [(-.030, .018), (-.015, .023),
                       (-.013, .045), (.015, .045)], DARK, 8)
                rod(k, (x, v, 3.121), (x+.086*s, v, roof-.004), .007, GREEN, 8)
            else:
                plank(k, (x, v, roof-.014), (.083, .081, .046), DARK, .006, axis=0)
            rod(k, (x, v, 3.086), (x, v, 3.115), .012, BRASS, 6)
            rod(k, (x, v, 2.98), (x, v+s*.023, 2.98), .008, BRASS, 8)
    for s in (-1, 1):
        y = LANE+s*.217
        plank(k, (78.794, y+s*.022, 2.973), (8.538, .074, .036), GREEN)
        plank(k, (78.795, y, 2.994), (8.502, .029, .012), POLISH, .002)
        # Flared toe and a dark sheltered undercut, unlike the bearing face.
        plank(k, (78.787, y+s*.044, 2.964), (8.535, .019, .042), DARK, .003)
        for x in (74.592, 82.976):
            plank(k, (x, y, 3.03), (.065, .053, .071), COPPER, .007)
            rod(k, (x, y-s*.036, 3.025), (x, y+s*.035, 3.025), .009, BRASS)
        for j, x in enumerate((76.98, 77.04, 77.1, 82.30, 82.36)):
            # Centring strokes cut into the inner angle at the two working stops.
            plank(k, (x, y-s*.015, 2.973), (.013, .005, .020), WHITE if j != 2 else BRASS, .001)


def head(k):
    # The undercarriage passes below the running face. Both axle trees
    # are inboard; the overhung ends accept the replaceable hollow hubs.
    for s in (-1, 1):
        v = s*.166
        plank(k, (0, v, .016), (.314, .031, .031), GREEN, .006)
        for x in (-.112, .112):
            plank(k, (x, v, .072), (.048, .024, .106), COPPER, .007)
            rod(k, (x*.45, v, .018), (x, v, .088), .009, DARK, 10)
            turned(k, (x, 0, .116), s*Y, [(.144, .010), (.147, .015), (.159, .015),
                   (.17, .006), (.237, .006), (.238, .012), (.243, .012), (.247, .008)], POLISH, 12)
        turned(k, (0, s*.217, 0), Z, [(0., .031), (.011, .032), (.021, .023),
               (.026, .016)], BRASS, 20)
    plank(k, (0, 0, .016), (.056, .45, .029), DARK, .004)
    # The little pressure pot and crossed stays sit in the shadow of the yoke.
    turned(k, (0, 0, 0), Z, [(-.027, .037), (-.021, .044), (.043, .048),
           (.056, .044), (.064, .023)], COPPER, 24)
    for x in (-.112, .112):
        plank(k, (x, 0, .042), (.023, .34, .028), GREEN, .004)
        rod(k, (x, -.151, .048), (0, .134, .011), .005, BRASS, 8)
    for s in (-1, 1):
        rod(k, (0, .02*s, .051), (0, .214*s, .013), .006, COPPER, 10)


def wheel(k):
    # A real bore, a relieved web and one brass dog on the side face to
    # read the direction of roll even from down the street.
    turned(k, (0, 0, 0), Y, [(-.015, .012), (-.014, .014), (-.006, .015),
           (-.004, .028), (-.011, .030), (-.011, .034), (-.009, .036),
           (.009, .036), (.011, .034), (.011, .030), (.004, .028),
           (.006, .015), (.014, .014), (.015, .012), (.015, .0066),
           (-.015, .0066)], DARK, 36, True)
    stain(k, 0, POLISH, lambda x, y, z: np.clip((np.hypot(x, z)-.029)/.007, 0, 1))
    rod(k, (.019, -.009, 0), (.019, .009, 0), .0038, BRASS, 8)


def guide(k):
    # Even fully nested the flares must fit through the next sleeve.
    turned(k, (0, 0, 0), Z, [(0, .025), (.0015, .026), (.005, .026),
           (.006, .025), (.298, .025), (.299, .0257), (.305, .0257),
           (.306, .024), (.306, .0224), (0., .0224)], COPPER, 24, True)
    stain(k, 0, POLISH, lambda x, y, z: .85*(z < .006)+.56*(z > .298))
    stain(k, 0, DARK, lambda x, y, z: np.hypot(x, y) < .023)


def fork(k):
    for s in (-1, 1):
        y = s*.217
        # Two long, very narrow pads under the seventh cane at either
        # side. The outer runners are untouched, so the load can slide home.
        plank(k, (.039, y, -.036), (.451, .023, .024), GREEN, .004)
        plank(k, (.007, y, -.022), (.333, .009, .007), WHITE, .001)
        turned(k, (.255, y, -.033), Z, [(-.023, .010), (-.017, .017),
               (-.004, .017), (0., .013)], BRASS, 20)
        rod(k, (.255, y, -.062), (.255, y, -.040), .007, COPPER, 8)
    plank(k, (.216, 0, -.046), (.028, .449, .020), DARK, .004)
    for i in range(-2, 3):
        plank(k, (.216, i*.013, -.056), (.018, .0065, .005), BRASS if i else WHITE, .001)


def build(lib):
    wind_court.build(lib)
    for name, make in (('WindRail', way), ('DrawHead', head), ('ClutchWheel', wheel),
                       ('ReedTube', guide), ('PeelFork', fork), ('EastThroat', east_throat.crook),
                       ('EastGate', east_throat.gate), ('EastTell', east_throat.tell)):
        k = Kit()
        make(k)
        k.write(lib, 'SM_'+name)


if __name__ == '__main__':
    art = Assets(Path(sys.argv[1]))
    build(art)
    art.commit()
