"""Senn's sounding cup. Survey metres in the loose tool frame.

A pierced heel lets the sample drain between strokes. Copper is rubbed pale
at the rolled lip, green under the crimp; a fired sleeve bridges both collars.
Use the existing spillway families, not a new surface graph.
"""
from pathlib import Path
import sys
import numpy as np
from cistern import Yard, spindle, tube, tint, CLAY, SLIP, OXIDE

COPPER = (.365, .134, .057, .3)
POLISH = (.538, .263, .114, .3)
HEEL = np.array([-.3502, 0., -.4015])


def grip(g):
    # True cylindrical land: no helical ridges inside the finger pads.
    spindle(g, (0, 0, 0), [(.013, -.071, .54), (.01504, -.062, .79),
            (.01504, -.055, .96), (.01504, .068, 1.21), (.015, .072, .81),
            (.013, .075, .61)], tint(CLAY, .73), n=64)
    for z, sign in ((-.061, -1), (.069, 1)):
        profile = [(.0148, 0, .66), (.0181, .001, 1.1), (.0183, .003, 1.18),
                   (.0164, .005, .73), (.0168, .009, .92), (.014, .012, .74)]
        spindle(g, (0, 0, z), [(r, h*sign, v) for r, h, v in profile[::sign]], COPPER)
        spindle(g, (0, 0, z+.007*sign), [(.0165, -.0014, .87), (.0174, 0, 1.02),
                (.0165, .0014, .9)], SLIP)
    spindle(g, (0, 0, .077), [(.013, .001, .5), (.0147, .006, .82), (.0131, .008, 1.),
            (.008, .01, 1.1), (.005, .009, .83)], OXIDE)
    spindle(g, (0, 0, .084), [(.005, 0, .73), (.0057, .003, 1.), (.003, .005, 1.)], POLISH)


def pan(g):
    profile = [(.004, .000, .63), (.021, .000, .72), (.027, .001, .88),
               (.032, .005, .93), (.035, .012, .72), (.037, .025, .81),
               (.039, .043, 1.), (.04, .050, .79), (.043, .052, .93),
               (.044, .054, 1.16), (.0435, .056, 1.3), (.0415, .057, 1.19),
               (.039, .056, 1.09), (.0375, .054, 1.), (.037, .048, .91),
               (.0345, .026, .74), (.032, .012, .74), (.029, .006, .7),
               (.021, .004, .63), (.004, .004, .47)]
    spindle(g, HEEL, profile, COPPER, n=64, loop=True)
    # Planished facets; the cold bloom survives underneath the rolled rim.
    p, _, c, _ = g.parts[-1]
    q = p-HEEL
    angle = np.arctan2(q[:, 1], q[:, 0])
    c[:, :3] *= (1+.075*np.sin(23*angle+.3*np.sin(7*angle)))[:, None]
    bloom = np.exp(-((q[:, 2]-.05)/.004)**2)*(.51+.25*np.sin(5*angle))
    c[:, :3] += (OXIDE[:3]-c[:, :3])*bloom[:, None]
    for z, r in ((.013, .0352), (.045, .0393)):
        spindle(g, HEEL+[0, 0, z], [(r-.0007, -.0014, .79), (r+.0009, -.0009, 1.),
                (r+.0011, .0005, 1.), (r, .0015, .91), (r-.0009, .001, .66)],
                POLISH, loop=True, n=48)
    # Graduations face both the operator and the gallery. The middle mark
    # is longer; solid inlaid strips ride the changing diameter of the wall.
    for az in (-2.72, -.94):
        for k in range(5):
            z = .018+k*.00565
            r = np.interp(z, [.012, .025, .043], [.035, .037, .039])
            a = az+np.linspace(0, .53 if k == 2 else .26, 9)
            line = np.stack((r*np.cos(a), r*np.sin(a), np.full_like(a, z)), 1)
            tube(g, HEEL+line, .00105, SLIP, across=(0., 0., 1.), n=8)


def build(lib):
    g = Yard(5732)
    grip(g)
    # Forged swan neck: vertical out of the heel of the hand, bent back
    # at the bowl. Centre the joint on the outside cheek, short of the bore.
    path = [(0, 0, -.07), (0, 0, -.10), (-.004, 0, -.119),
            (-.016, 0, -.14), (-.046, 0, -.167), (-.221, 0, -.294),
            (-.275, 0, -.331), (-.296, 0, -.352), (-.306, 0, -.37),
            (-.308, 0, -.383)]
    tube(g, path, [.012, .011, .011, .01, .0081, .0076, .008, .009, .009, .008], COPPER, n=24)
    spindle(g, (0, 0, -.101), [(.011, 0, .68), (.013, .006, 1.), (.012, .012, .87),
            (.013, .019, 1.11), (.012, .0315, .81)], OXIDE)
    for z in (.021, .034):
        spindle(g, HEEL+[.036, 0, z], [(.005, 0, .66), (.005, .012, .89),
                (.0055, .015, 1.02), (.003, .017, 1.12)], POLISH, axis=(1, 0, 0), n=16)
    pan(g)
    g.emit(lib, 'SM_SampleCup')


if __name__ == '__main__':
    from assets import Assets
    output = Assets(Path(sys.argv[1]))
    build(output)
    output.commit()